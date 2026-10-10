> **Retired 2026-09-27.** The `safe-agent-lab` isolation lane and the disposable/QEMU runtime
> modules this report cites were removed by the owner's decision. Every path below that
> points into `safe-agent-lab/` or `runtime/protocol_{disposable_worker,lima_*,qemu_*,vm_ingress,
> live_broker,safe_replacement_preflight}*` no longer exists. The report is kept as a dated
> historical record of what was measured then, not as current capability. See
> `manifest.yaml` -> `retired_isolation_lane`.

# Protocol verification report

Date: 2026-08-23
Scope: `/Users/luisbrel/Desktop/agents/personal/protocol` and the existing
agent runtime security boundaries  
Cross-computer handoff: read `personal-protocol/protocol/CURRENT_STATUS.md` before
interpreting this historical report or changing live state.
Live mutations: 10 dedicated Protocol agent creations and 37 custom Protocol channel membership assignments; no tool/MCP mutations  
Agent starts: one intentional Safe ACP v2 canary; all ten dedicated Protocol
workers were stopped after the canary and read back with no runtime PID

## Current authoritative closeout — 2026-08-23

The older numbered sections below are historical snapshots. The current state
is: **181 Protocol tests passed**; the prior Buzz baseline was **2,775 desktop
Rust tests passed (20 ignored)** and **5,397 frontend tests passed** before the
latest MCP-policy patch; all
ten Protocol agents are stopped with no managed Protocol runtime PIDs; the
current redacted store contains 42 total rows, and no Protocol worker process
was observed.
Stored Protocol policy and
inventory are clean, including 10 instance rows matched to 10 key-less
definition rows (20 backing rows total); a live Safe ACP v2 initialization
canary completed with the pinned wrapper, explicit no-tools MCP server, no-memory/
read-only policy, ten initialized children, and clean shutdown. Live redacted
relay-to-disposable-worker dispatch and a live hostile-text redaction probe
are also proven; persistent and legacy Lima ingress plus private content
transfer are disabled. A disposable native Buzz v2 provider probe also passed:
the official Buzz ACP and agent completed a real owner-authored relay turn
inside the guarded QEMU fixture, the independent host observer verified the
child surface and identity binding, and undeploy restored the clean snapshot.
Activation remains blocked for the managed Protocol route because the probe is
disposable/synthetic: no Protocol row has a durable managed provider
assignment, installed-Buzz effective isolation is not independently proven,
and provider-owned credential custody is unavailable. The legacy VZ Lima
fixture remains quarantined, while the separate QEMU fixture provides the
approved guarded snapshot mechanism with bounded storage. See the current receipts under
`personal-protocol/protocol/*receipt.v1.json` and the latest readback files.

The final redacted verification receipt is
`personal-protocol/protocol/native-gate-closeout-receipt.v1.json`. The exact QEMU
fixture now passes its storage/snapshot predicate with one `protocol-clean`
snapshot, no detached disks, and no duplicate snapshot artifacts. The managed
Buzz route remains stopped and fail-closed: the effective-isolation guard exits
`78`, the remote-provider guard exits `78` with zero durable Protocol provider
assignments, and credential preflight exits `78`. A synthetic in-memory
credential lifecycle passes, but the current metadata-only Buzz Keychain lookup
finds no managed provider item; no raw credential was persisted or exposed.
Source hardening is complete and the latest candidate app bundle builds, but
the installed `/Applications/Buzz.app` is the official 0.5.18 release rather
than the hardened candidate. Its published asset digest matches, while local
`codesign --verify --deep --strict` fails and `spctl --assess` returns an
internal error; trusted signed/notarized status is therefore still open. The
credentialless disposable replacement preflight passes and remains the only
admissible route.

The canonical native closeout gate IDs are recorded in `manifest.yaml` and
`readback.v2.json`: `buzz_effective_per_agent_isolation`,
`persistent_isolated_worker_target`, `managed_provider_credential_lifecycle`,
and `native_buzz_dispatch_relay`. The disposable probe closes only the
provider-wire/child-dispatch evidence; the managed-route gates remain open.
The source-level Buzz environment hardening is validated in
`buzz-source-hardening-receipt.v1.json`, but the installed official Buzz app
does not contain the fork's hardening and no durable managed Protocol
assignment exists.

Latest bounded recheck on 2026-08-23: effective isolation `78`, remote
provider `78`, credential preflight `78`, native activation `78`, QEMU audit
`0`, and credentialless disposable replacement preflight `0`. The live store
still has 42 rows, 20 Protocol rows, zero provider assignments, zero runtime
PIDs, and no auto-start Protocol rows. The installed Buzz executable remains
`78aafe1e...`; the source-only candidate executable is
`e85d7aae...` and was not installed. The full Rust suite was not rerun after
the latest MCP-policy patch because Cargo could not fetch uncached
`allocator-api2` from unavailable crates.io DNS.

Codex CLI is installed at `/Users/luisbrel/.local/bin/codex` and reports
`codex-cli 0.148.0`. Buzz Settings currently shows `Codex` and
`Protocol Safe ACP v2` as `Ready`; this is local runtime registration only and
does not close any native gate. The persisted Safe ACP repair is now complete
for all ten Protocol instances:
the fixed launcher, no-tools MCP server, read-only Codex policy, and per-agent
state code are present in every stopped instance. This is durable local-store
evidence, not provider-issued proof that Buzz will honor the effective child
surface; the latter remains a separate fail-closed gate.

The official Buzz provider wire was exercised safely with a synthetic identity
and loopback-only relay/model gateway. It returned a v2 deploy acknowledgement,
ran the official Buzz ACP plus official Buzz agent inside the guarded aarch64
QEMU fixture, completed one harmless deterministic model turn from an
owner-authored event, passed the independent host observer, removed the guest
payload, and restored the clean snapshot. The durable redacted evidence is
`personal-protocol/protocol/native-buzz-live-probe-receipt.v1.json`. This proves the
disposable provider/child path; it is not a durable Protocol assignment,
installed-artifact proof, or real-credential test.

A separate synthetic provider custody proof passed temporary Keychain metadata
custody, encrypted recovery sealing, rotation, revocation, recovery, and
cleanup. The Buzz fork now has a v2 lifecycle seam and typed vault, but the
installed application/provider has not completed a live Buzz round-trip, so
this proof still does not satisfy the managed credential gate.

## Native-provider hardening pass — 2026-08-23

The Buzz fork now requires a separately discovered
`buzz-host-observer-protocol-qemu` executable for native provider deploys. The
observer is invoked with a cleared environment and validates the live guest
worker command, fixed aarch64 Buzz binary hashes, redacted worker identity
binding, QEMU snapshot/storage state, loopback relay delivery, and worker
completion. It also independently runs the redaction-safe provider credential
lifecycle proof and supplies the credential fields used in the validated v2
receipt. Provider claims are not accepted as isolation or dispatch evidence.

The QEMU provider now starts the synthetic relay on the exact target port before
creating the reverse tunnel. The guard requires one exact fixture and one exact
`protocol-clean` snapshot, honors `LIMA_HOME`, and requires stopped state before
restore. The fresh development probe `.app` bundle builds at
`/Users/luisbrel/Desktop/agents/vendor/buzz/desktop/src-tauri/target/release/bundle/macos/Buzz Protocol Probe v2.app`
with `buzz-desktop` executable SHA-256
`8d4c1fd27143975af7cf3c5dfffb66ded4b4b8a15a9d3d17b58df76e026befdf`.
The optional DMG step still fails; the installed `/Applications/Buzz.app` was
not changed.

Current evidence after this pass: QEMU guard **passes**, credential lifecycle
proof **passes** for the synthetic provider scope, the native Buzz probe
**passes**, the full Buzz desktop lib suite is **2,775 passed, 20 ignored, 0
failed**, the Buzz frontend suite is **5,397 passed**, and the full Protocol
suite is **178 passed**. All ten Protocol
agents remain stopped. The managed activation gates remain closed because the
installed Buzz route, durable assignment, and provider-owned credential
custody are still not proven.

The refreshed development UI was separately built with bundle identifier
`xyz.block.buzz.protocolprobe.v2` and observed running beside the installed
`xyz.block.buzz.app`. It used an isolated store and created only a disposable
local identity artifact during first startup. That store was removed after the
test; the Protocol store was not touched. This is recorded at
`personal/protocol/buzz-probe-app-startup-receipt.v1.json` and does not upgrade
the disposable provider receipt into managed dispatch proof.

## Source-integration pass — 2026-08-23

The Buzz fork now includes capability negotiation, deployment-bound redacted
receipts, durable assignment sidecars, a dedicated OS-keyring credential vault
with generation checks, raw-credential removal plus active-vault-reference
resolution for remote payloads, and a second closed-world environment filter
at the ACP child boundary. The QEMU fixture now performs guest-PID checks and
guarded lifecycle cleanup.

This does not change the activation result. The installed Buzz app was not
replaced, the bundled provider remains v1, the Protocol QEMU provider remains
a synthetic fixture, and no managed Protocol agent was started. The latest
Python verification is **178 passed** and Python provider files compile. A
Rust-enabled Cargo check is still required for the latest Buzz fork edits
before building or installing an artifact.

| Gate | Current evidence | Status |
|---|---|---|
| Buzz effective per-agent isolation | independent observer receipt for disposable QEMU child; no installed-artifact/managed-roster proof | OPEN |
| Persistent isolated worker target | guarded QEMU snapshot fixture only; no managed Buzz assignment | OPEN |
| Managed provider credential lifecycle | synthetic provider custody receipt; no provider-owned Buzz credential round-trip | OPEN |
| Native Buzz dispatch/relay | live disposable Buzz v2 provider + observer + ACP/agent relay receipt; no durable managed Protocol assignment | OPEN |

## Result

`NOT READY FOR ACTIVATION`

The Protocol manifests pass their structural and default-deny checks. The
existing bounded gateway and safety suites also pass. However, the end-to-end
claim that hostile online content cannot activate tools is not proven because
the role/capability gateway is not wired into the generic MCP dispatch path.

## Passing checks

- All Protocol YAML and JSON files parse successfully.
- The historical test snapshot in this section recorded **77 tests**; the
  current Protocol suite passes **178 tests**, including the strict
  relay gateway, credential custody, and two-layer child-environment checks.
- The disabled-by-default live relay observer completed a real bounded
  observation using owner NIP-42 authentication and the exact `verify`
  subscription. The live channel message kind was corrected from `1` to `9`
  after a metadata-only relay diagnostic; kind `9` is the Buzz/NIP-29 group
  chat message event. The observer then verified a fresh Buzz UI message with
  `LIVE_VERIFIED_EVENT_OBSERVED` (`events_received=2`, `events_verified=1`).
  The stopped PPL identity was separately rejected by the relay as
  `restricted: not a relay member`.
- A concurrent owner-authenticated scan of all 7 channels assigned to PPL-01
  (`inbox`, `command`, `today`, `briefs`, `weekly`, `approvals`, `verify`)
  authenticated and reached `EOSE` on every channel. The earlier zero-event
  result was caused by the incorrect kind-1 filter, not by a missing relay
  publication path.
- Three harmless test messages were sent from Buzz to private `#verify`; the
  live observer saw the kind-9 events, rejected the older ones as stale, and
  cryptographically verified the fresh one. The Buzz UI-to-relay publication
  path is now proven for read-only observation.
- Agent, channel, section, binding, capability, manifest, and readback
  references are consistent.
- 10 dedicated Protocol agents, 40 observed Protocol channels, and 10 bindings match.
- All 37 custom Protocol channels received only the agent memberships declared in
  `bindings.yaml`; the human-facing Start Here channels remain unassigned.
- Buzz Runtime readback shows `Start on launch` off for the inspected dedicated
  agents and all ten Protocol agents are stopped. A redacted managed-state
  snapshot currently contains 42 records, ten Protocol-name records, no
  Protocol runtime PIDs, and ten `is_active` flags; those backing flags do not
  prove a running process.
- No Protocol-specific MCP was attached, but the updated Buzz 0.5.18 Runtime
  tab explicitly reports inherited `computer-use` and `node_repl` MCP servers
  "From config file (`/Users/luisbrel/.codex/config.toml`)". That global file
  also currently has `approval_policy=never`, `sandbox_mode=danger-full-access`,
  and the `node_repl` MCP configured. Their isolation from Protocol authority
  is therefore not proven and the global configuration must not be changed for
  a Protocol-only fix.
- Every minimum Protocol tool set is empty; every future candidate is disabled.
- All declared future `server:tool` names exist in the candidate MCP catalog.
- Protocol defaults deny network, browser, shell, filesystem, credentials,
  memory writes, and external effects.
- Direct gateway negative checks passed: safe local read admitted; unknown
  role/capability, open-world access, and writes denied.
- Existing core/server, network-policy, and staged-rollout tests passed:
  6 tests.
- Existing bounded role-gateway and local-transport tests passed: 7 tests.
- Selected policy, executor, agent, quarantine, red-team, security-flow, and
  approval tests completed successfully.
- Initial Buzz readback confirmed 10 existing agents showing `Start Agent`, 40
  Protocol channels, and no default environment variables.
- A later Protocol-only Buzz pass created ten dedicated agents with explicit
  Codex + `gpt-5.6-luna` settings: Northstar, Tempo, Hearth, Cadence, Lumen,
  Atlas, Ledger, Mirror, Sentinel, and Forge. Their declared channel
  memberships were applied, and all ten were individually stopped afterward.
  No Protocol-specific tools or MCPs, credentials, or global defaults were
  changed; inherited Codex MCPs are documented as a separate blocker below.
- Buzz's installed `buzz-acp` harness was inspected and a local `Protocol Safe
  ACP` custom harness was registered for future testing. A text-only Lumen
  canary assignment was attempted, but readback showed Buzz still retained
  `mcp_command=buzz-dev-mcp` and the inherited `computer-use`/`node_repl` MCPs.
  Lumen was never started; the assignment was rolled back to native Codex, the
  wrapper argument was removed, and the temporary environment variable was
  removed. The custom harness remains registered but unassigned.
- Final managed-agent readback for all ten dedicated Protocol agents is
  `runtime=codex`, `model=gpt-5.6-luna`, empty `agent_args`, no environment
  variables, `start_on_app_launch=false`, and no runtime PID.
- The new Protocol-only gate contract passed 5 tests covering community
  mismatch, unknown identity, channel isolation, forbidden operations, and
  disabled/unknown tools.
- The new strict Protocol ingress adapter passed 5 additional tests covering
  malformed/unverified envelopes, community/display-name spoofing, disabled
  tools, exactly-once forwarding, and downstream failure without retry.
- The unregistered Buzz adapter seam passed 3 additional tests proving
  disabled-by-default behavior, continued real-gate denial, and forwarding
  only after an injected admission decision.
- The standalone Protocol supervisor seam passed 9 tests covering its disabled
  default, verifier-marked-event requirement, relay/community/agent/channel
  checks, owner-only routing, prompt-injection text treated as data, zero-tool
  behavior, oversize-message rejection, and transport identity not being
  replaceable by tool arguments. It is not registered with Buzz.
- The strict Buzz event transport seam passed 9 tests covering disabled
  default, missing/invalid verifier results, stale/future events, bounded
  replay protection, unverified claims, wrong relay, cross-channel routing,
  and prompt-injection handling. It does not open a relay or read credentials.
- The offline Buzz provider verifier passed 6 tests covering BIP-340 event
  ID/signature validation, NIP-OA owner-attestation conditions, channel-tag
  binding, target-agent/configuration binding, forged raw trust fields, and
  invalid signatures. It is implemented locally but has no live Buzz callback.
- The pure verified relay gateway contract passed 5 tests. It strictly parses
  `EVENT`, `EOSE`, and `NOTICE` frames for one subscription, applies kind,
  channel, size, freshness, replay, and signature checks, and emits only a
  verifier-marked owner event. It is disabled by default, opens no sockets,
  reads no credentials, and is not registered with Buzz.
- The credential-launch preflight passed 3 tests. It requires the exact
  Protocol relay, validates only credential/attestation shape without logging
  values, and rejects inherited MCP-hook environment overrides before ACP
  startup.
- The redaction-safe credential custody audit passed 2 tests. The Buzz
  managed-agent store and standalone `identity.key` are owner-only (`0600`)
  and contain provider-managed identity material; the custom Protocol harness
  file is `0644` but contains no sensitive fields. The application-support
  tree has 47 regular files, including 34 logs and 5 retention databases;
  33 logs and all 5 retention files are group/world-readable. A redacted scan
  found nsec-shaped material only in the identity key and managed store, not
  logs or retention files. The audit emitted no credential values. File mode
  is not proof of encryption, keychain protection, or a rotation/recovery
  procedure, so those remain unproven.
- The disposable loopback probe also showed that `buzz-acp` forwards the
  generated test identity variables `BUZZ_PRIVATE_KEY`, `BUZZ_AUTH_TAG`, and
  `BUZZ_RELAY_URL` into a direct child worker. This used only a generated test
  identity and local ephemeral relay ports; it did not use the live Protocol
  relay or managed Buzz credentials.
- The local two-layer candidate launcher now has a second child-environment
  scrubber. It removes Buzz identity variables, `SSH_AUTH_SOCK`, and
  `PYTHONPATH` before Codex starts while retaining only constrained
  `CODEX_CONFIG` and fixed runtime variables. A disposable child-process
  assertion passed. This does not prove the Buzz-managed path uses the
  scrubber.
- The standalone observer at
  `/Users/luisbrel/Desktop/agents/personal/protocol/runtime/protocol_live_relay.py`
  reads the owner/agent identities only in memory, uses owner authentication
  for the current relay-member read-only path, sends one narrow subscription,
  and can invoke a callback only after the offline gateway marks an event
  verified. It never publishes or starts a worker.
- The local replacement fixture passed end-to-end with generated test keys:
  `signed event -> gateway -> observer callback -> Lima receiver ->
  VM_TEXT_ACCEPTED`. This proves the safe downstream boundary only; it is not
  a live Buzz event or model-worker proof.
- The separate broker at
  `/Users/luisbrel/Desktop/agents/personal/protocol/runtime/protocol_live_broker.py`
  is implemented but requires three independent latches. After a verified event
  it can call only the fixed Lima receiver; it cannot call Buzz ACP, MCPs, or a
  model. Its live handoff remains intentionally unrun because forwarding the
  private Buzz message body to the disposable VM requires explicit approval.

## Current local hardening update — 2026-08-22

The remaining locally actionable safety gaps were tightened without starting a
Protocol agent or attaching a tool:

- The fixed Buzz Protocol child adapter now launches the bundled Codex ACP
  runtime inside a macOS deny-exec sandbox. The profile allows the approved
  Node ACP binary but denies descendant process execution; a post-change
  canary confirmed that a requested `/bin/sh` launch returns `EPERM`. This is
  defense in depth for the managed Protocol harness, not a change to Buzz's
  unrelated global Runtime configuration.

- The nested Codex launcher now parses `CODEX_CONFIG` and accepts only the
  exact Protocol policy: `approval_policy=never`, `sandbox_mode=read-only`, an
  empty `mcp_servers` map, and memories disabled. Tampered or malformed policy
  input is rejected before Codex starts.
- The broker now returns success only for
  `LIVE_VERIFIED_EVENT_OBSERVED` with an accepted VM receipt. A subscription
  with no event cannot be reported as a successful handoff.
- The old `limactl shell` per-message handoff remains as a disposable fixture,
  but the broker now targets
  `personal/protocol/runtime/protocol_lima_socket_ingress.py`: one fixed
  host-loopback port (`18501`), one bounded JSON line, one bounded metadata
  receipt, no shell command, no environment forwarding, and no SSH management
  credential per message.
- The guest-side fixed receiver is
  `safe-agent-lab/agent/verified_socket_receiver.py`. It accepts only the
  fixed PPL-01 identity and `verify` channel UUID, runs as the unprivileged
  `agent` service account, has no tools or credentials, and has no outbound
  network client. The Lima template provisions it root-owned with a
  loopback-only port forward and a catch-all port-forward deny rule.
- `limactl validate safe-agent-lab/vm/safe-worker.yaml` passes. A separate
  disposable `safe-agent-oneway` VM was created from that template and read
  back: the receiver was `root:root` mode `0555`, the `agent` and netlock
  services were active, no virtiofs host mount or sensitive environment name
  was present, and the synthetic kind-9 chain
  `fake signed EVENT -> gateway -> observer -> fixed socket -> VM receiver`
  returned `LIVE_VERIFIED_EVENT_OBSERVED` and `VM_SOCKET_TEXT_ACCEPTED`. The
  disposable VM was deleted after the test. This proves the replacement
  transport end to end with synthetic data, but not a live Buzz message body
  or model worker.
- The pre-existing `safe-agent-base` instance was deliberately not rebuilt;
  its current readback remains the legacy SSH text-fixture state. The new
  template must be applied to the intended persistent VM before using it as a
  worker runtime.

This historical section recorded the offline Protocol suite as **77 passed**.
The current offline Protocol suite is **178 passed**. The live verified event
path is now proven for owner-authenticated observation, and the standalone
one-way socket transport is proven on a disposable VM. The remaining blockers
are the unregistered Buzz managed dispatch path, inherited MCP/sandbox
isolation, the non-member PPL identity, and explicit approval to forward the
private test message body into the disposable VM. The broker now requires both
an explicit CLI flag and a separate content-transfer latch for that action. All Protocol agents remain
stopped and no canary is authorized.

The non-secret rotation and recovery checklist is stored at:

`/Users/luisbrel/Desktop/agents/personal/protocol/credential-rotation-runbook.md`

It deliberately does not automate, request, or copy provider-managed private
material. No rotation has been attempted because Buzz does not expose a
verified rotation/revocation contract in the current surface.
- A disposable loopback relay probe exercised the installed Buzz 0.5.17
  `buzz-acp` process with a generated test identity. NIP-42 authentication and
  subscription succeeded; with `--mcp-command` omitted, `--permission-mode
  plan`, and the other text-only flags, a valid test event reached a fake ACP
  worker and the worker observed no non-empty `mcpServers` configuration. A
  no-event control reached no worker prompt.
- Lima 2.2.0 was installed and the repository's `safe-agent-base` VM was
  started with the Apple `vz` backend. Read-only guest checks confirmed the
  unprivileged `agent` user, denied sudo, no host filesystem mounts, active
  outbound network lock, and no Buzz/API/secret environment variables. The VM
  also could not see the host Protocol path, and a bounded HTTPS probe timed
  out under the guest firewall. The VM is not connected to Buzz.
- The fixed host-controlled Lima text handoff passed one end-to-end fixture:
  a locally BIP-340-verified owner event reached the guest receiver and
  returned `VM_TEXT_ACCEPTED`. The receiver has no tools, credentials,
  network client, or subprocess logic. This proves only a disposable
  downstream handoff; it does not prove a Buzz connection or production
  one-way isolation.
- The Protocol gate compiles and has no network, shell, or dynamic-execution
  dependency.
- A non-secret managed-state audit found local Buzz identity material present
  in all 10 Protocol agent records. No private key or authentication secret was
  copied into the repository, shell environment, logs, or wrapper configuration.
  Public identifiers in the checked-in scope files are not credentials. Rotation or
  deletion was not performed because it would change external identities and
  could break existing channel bindings.
- A preserved live-log audit scanned 34 agent log files: 30 contained the
  provider-managed `buzz-dev-mcp` command (45 matches total), while none showed
  a Protocol Safe ACP launch, wrapper-latch rejection, tool enumeration, or a
  live verified-event callback. The Protocol Lumen logs did show successful
  connections to `wss://protocol.communities.buzz.xyz`, so relay reachability
  is established but does not establish event verification or tool isolation.

## Blocking findings

### 1. Gateway is not proven to protect every dispatch path

`RoleCapabilityGateway` correctly rejects unknown roles and capabilities when
called directly. But the generic `handle_request()` path accepts a registry
and tool name without agent ID, channel ID, or capability ID. A live harness
could therefore bypass the Protocol manifest unless its adapter explicitly
calls the gateway first.

The new Protocol-only gate contract lives at:

`/Users/luisbrel/Desktop/agents/personal/protocol/runtime/protocol_gate.py`

It is tested but intentionally unconnected to Buzz, Claude Code, Goose,
or any MCP transport until a verified community-hook contract exists.

The adapter contract is implemented at:

`/Users/luisbrel/Desktop/agents/personal/protocol/runtime/buzz_adapter.py`

with the strict ingress contract at:

`/Users/luisbrel/Desktop/agents/personal/protocol/runtime/protocol_ingress.py`

It remains `implemented=true`, `registered=false`, `enabled=false`, and
`live_buzz_hook=false`. It accepts only the exact `protocol-ingress.v1`
tool envelope plus a separate `AuthenticatedIdentity` context from a verified
transport. It calls the Protocol gate and forwards to an injected downstream
handler only after admission. It is not registered with any shared harness,
MCP registry, or Buzz runtime; the local contract cannot itself prove the
upstream Buzz identity implementation.

Evidence:

- `/Users/luisbrel/Desktop/agents/tools/agent-core/core/capability_gateway.py`
- `/Users/luisbrel/Desktop/agents/tools/agent-core/core/server.py`

The loopback probe also supplied a decisive negative control: the same test
event with its BIP-340 signature replaced by zero bytes still reached the fake
ACP worker. This shows that Buzz ACP trusts events delivered by its relay
connection; its internal NIP-OA/Nostr routines do not constitute a
configurable, independently verified inbound gate for agent dispatch. The
local verifier must therefore sit before Buzz ACP or replace that transport.

The new offline gateway contract is at:

`/Users/luisbrel/Desktop/agents/personal/protocol/runtime/protocol_verified_relay_gateway.py`

It is a component boundary, not a live relay connector. NIP-42
authentication, WebSocket handling, credential custody, and one-way isolated
worker ingress remain separate requirements.

### 2. Provider identity and dispatch wiring are not yet proven

The Buzz UI now shows the intended Protocol roster, memberships, Codex/Luna
overrides, and stopped state. The live observer now proves owner relay
authentication, kind-9 event reception, signature verification, and channel
binding for a fresh Buzz UI message. It does not prove that Buzz's managed ACP
dispatch path invokes the local verifier or the isolated worker; that adapter
therefore remains unregistered and disabled. The PPL agent key is still not a
relay member, so the observer uses the owner identity for this read-only path.

### 3. Inherited Codex MCPs are not isolated yet

The Buzz 0.5.18 Runtime tab for a dedicated Protocol agent reports
`computer-use mcp` and `node_repl mcp` as enabled, explicitly sourced from
`/Users/luisbrel/.codex/config.toml`. These appear to be inherited
harness/runtime capabilities rather than Protocol-specific attachments, but
the current UI and local adapter do not prove that they cannot be invoked by a
Protocol agent.
The fresh stopped Northstar Runtime readback still shows `Runtime=Codex`,
`ACP command=buzz-acp`, and `MCP command=buzz-dev-mcp`; the edit surface exposes
instructions, harness, and model but no per-agent MCP or sandbox control.
The redacted backing-store snapshot contains an empty `mcp_command` string for
all ten Protocol records, but Buzz still resolves the effective Runtime to
`buzz-dev-mcp`; the empty value is therefore not a verified disable-inheritance
setting.
Until Buzz provides a per-agent MCP denylist or a verified harness sandbox,
Protocol activation must remain blocked. “No Protocol-specific MCP attached”
must not be treated as “no callable runtime capability.”

The local fail-closed candidate wrapper and Protocol channel/identity scope are
stored at:

- `/Users/luisbrel/Desktop/agents/personal/protocol/runtime/protocol_safe_acp.sh`
- `/Users/luisbrel/Desktop/agents/personal/protocol/runtime/buzz_scope.yaml`
- `/Users/luisbrel/Desktop/agents/personal/protocol/runtime/protocol_safe_acp_system_prompt.md`

They are statically tested, but are not a live safety boundary until Buzz can
prove that its effective MCP command and inherited MCP list are replaced or
denied for the selected agent.

A candidate macOS `sandbox-exec` child profile was also tested, but the host
rejected the restrictive profile before the child could run. It was removed
from the active wrapper; no OS-level sandbox claim is being made.

The loopback test proves only the narrower standalone case: when `buzz-acp` is
launched directly with no `--mcp-command`, the fake worker received no
non-empty MCP server configuration. It does not prove that Buzz's managed UI
path replaces its inherited `buzz-dev-mcp`, nor that the real Codex process is
inside an OS or VM sandbox.

The stronger replacement boundary is now available as a disposable Lima VM:
the validated template uses `vz`, has no host mounts, denies guest sudo, and
has an active outbound-deny service. A real disposable-VM socket receipt was
proven locally, but the private live Buzz message body was not forwarded to it
because that is a separate data-transfer action requiring explicit approval.
No model worker is running in the VM. Host model runtimes exist, but no local
model artifacts are available to place inside the no-mount, no-egress VM, so a
genuine offline model pilot is not currently provisionable.

### 3D. Provider surface recheck — no supported per-agent isolation control

The Buzz 0.5.18 edit form was inspected without saving changes. It exposes
agent instructions, harness selection, model, owner-only sender policy,
parallelism, instance names, and environment variables. It does not expose a
per-agent MCP allowlist/denylist, effective MCP replacement, or sandbox
setting. The available `Protocol Safe ACP` harness choice therefore remains
insufficient: the earlier assignment test showed that Buzz retained the
managed `buzz-dev-mcp` command and inherited MCPs.

The installed `buzz-acp` help and binary surface expose `CODEX_CONFIG` and
permission modes, but those are process configuration seams, not proof that
the Buzz-managed UI path removes inherited MCPs or creates an OS sandbox. No
environment variable or agent configuration was changed during this recheck.

The candidate wrapper was also tightened locally: the private key is no longer
placed in `buzz-acp` argv. `protocol_safe_exec.py` passes only the fixed relay,
managed identity, config, and minimal runtime variables to `buzz-acp`; the
second `protocol_safe_agent_exec.py` layer removes Buzz identity before Codex.
This is statically and dispositionally tested but remains unassigned; it does
not prove the Buzz outer MCP process is absent.

### 3C. Lima receiver handoff is proven, but live payload forwarding is gated

The host adapter is:

`/Users/luisbrel/Desktop/agents/personal/protocol/runtime/protocol_lima_socket_ingress.py`

The fixed socket transport was exercised on a disposable VM and returned
`VM_SOCKET_TEXT_ACCEPTED` with a metadata-only receipt. The live broker remains
disabled for private-content forwarding until the user explicitly authorizes
the known harmless `#verify` test body to be sent to that disposable receiver.
The broker now also has a separate redacted mode that forwards only a fixed
placeholder. Its first live attempt authenticated and subscribed, but Buzz was
locked before a fresh event could be sent; the sole observed event was stale,
so no VM handoff occurred and no message body crossed the boundary.

and the guest receiver is:

`/Users/luisbrel/Desktop/agents/safe-agent-lab/agent/verified_text_receiver.py`

The successful fixture path was:

```text
signed test EVENT -> offline relay gateway -> fixed limactl command
-> /home/agent.guest/.protocol/verified_text_receiver.py
-> metadata-only receipt
```

The receiver is guest-user-owned with mode `0500`, not root-owned. Lima's SSH
management channel is bidirectional and uses Lima-managed host control
credentials; guest stdout, stderr, and exit status return to the host. The
guest retains a NAT interface with the outbound lock, rather than having no
network device. Consequently `production_one_way_transport_proven` remains
false, and this handoff must not be connected to Buzz or treated as a live
agent sandbox.

### 3B. Managed identity material requires a separate review

The Buzz managed-agent store contains identity material for the ten Protocol
records. This is provider-managed state, not repository configuration. The
local readback deliberately records only its presence, never the values. Before
activation, confirm Buzz's storage protection and define a rotation/recovery
procedure. Do not copy these values into `.env`, the Protocol manifest, a
custom harness, or logs.

### 3A. Standalone supervisor seam

The local supervisor is at:

`/Users/luisbrel/Desktop/agents/personal/protocol/runtime/protocol_supervisor.py`

Its offline transport seam is at:

`/Users/luisbrel/Desktop/agents/personal/protocol/runtime/protocol_buzz_transport.py`

The offline provider verifier is at:

`/Users/luisbrel/Desktop/agents/personal/protocol/runtime/protocol_buzz_verifier.py`

It requires a verifier-marked transport event, maps Buzz channel UUIDs to
canonical Protocol channel IDs, checks agent public keys, relay, and channel
membership, enforces owner-only message routing, treats content as untrusted
text, and returns an empty tool list. Signature and owner-attestation
cryptography is now implemented in the offline provider verifier, but the
live Buzz connector still must call it before an event can receive the marker.
The supervisor itself has no network, process, filesystem, credential, or MCP
code and remains disabled/unregistered. It becomes useful only when it owns or
receives the complete verified Buzz ingress before any Buzz-managed agent
runtime.

### 4. Tool side-effect status is supplied by the tool definition

`Tool.side_effect` defaults to `False`. A dangerous handler incorrectly marked
read-only could avoid the approval gate. This is why no Protocol MCP server is
enabled yet.

### 5. Untrusted observations can reach the planner

The agent loop forwards tool observations into the next model message. The
Protocol policy says external content must be quarantined, but the runtime
path is not yet proven to enforce that quarantine before planning.

### 6. Memory writes need an explicit side-effect gate

The memory persistence path constructs `memory_state.write` without explicitly
marking it as a side effect. Protocol memory write candidates remain disabled.
`memory_preferences` was removed from the read-only candidate list because its
interface includes local writes.

### 7. Audit coverage is incomplete

Unknown/denied tool calls and some read arguments are not guaranteed to be
recorded as metadata-only denial receipts. This must be fixed before activation.

### 8. Credentials are not yet brokered per agent

The underlying credential helper can return values for requested keys. The
Protocol policy therefore keeps credentials completely disabled until a
per-agent broker and key allowlist exist.

## Existing unrelated baseline failures

The broad `venture-protocol/verification/validate_package.py` check is not green for
pre-existing dirty files outside the Protocol layer:

- `venture-protocol/mcps/servers/monitoring/features/watchers/core.py` does not
  match its existing `SHA256SUMS.txt` entry.
- `venture-protocol/skills/recovered/DESKS.md` contains an absolute user path.

These files were already modified and were not changed in this verification.

## Decision

Keep all Protocol agents stopped and all Protocol-specific tools/MCPs disabled.
The inherited Buzz runtime MCPs remain unisolated. The next safe engineering
step is to connect this still-disabled adapter to one verified
Buzz/community ingress hook only after that hook's identity contract is
confirmed, then add negative tests for prompt injection,
unknown tools, network, filesystem, shell, credentials, writes, and external
effects. Only after those tests pass should one text-only agent be piloted.
The live observer has observed and verified a real owner event. Managed Buzz
dispatch and live broker-to-VM forwarding remain unproven, so the Lima broker
is a prepared replacement boundary, not an activated worker.

## Current continuation recheck — 2026-08-22

The owner-authenticated live observer was rerun read-only with no callback,
broker latch, VM latch, content-transfer latch, publication, or agent start.
The relay connection authenticated and the narrow `verify` subscription reached
EOSE. It saw one stored event, rejected it as stale, and observed no fresh
verified event:

```text
auth_accepted=true
subscription_sent=true
eose_seen=true
events_received=1
events_verified=0
code=LIVE_SUBSCRIPTION_VERIFIED_NO_EVENT
```

This refreshes the relay health evidence but does not change the earlier proof
that a real owner event was once verified. It still does not prove that Buzz's
managed ACP dispatch invokes the local verifier, supervisor, or isolated VM.

The local child boundary was tightened without starting a Protocol agent:

- both launcher layers now use root-owned `/var/empty` for `HOME`, `TMPDIR`,
  and XDG config/data/cache paths;
- the child PATH no longer includes Homebrew or other user-installed command
  paths;
- the safe ACP command now passes an explicit empty `--mcp-command ""` in
  addition to the exact empty Codex `mcp_servers` map;
- `protocol_credential_preflight.py` now requires a separate custody latch and
  rejects secret-shaped log/retention exposure, missing owner-only files, and
  unproven provider encryption or rotation/recovery.

The current metadata-only credential audit remains unsafe for activation:
managed store and identity key modes are `0600`, but the Buzz application tree
contains 20 nsec-shaped matches, 33 group/world-readable log files, and 13
group/world-readable retention files. No credential values were printed or
copied. The custody preflight therefore returns the disabled code `78`.

The local Protocol suite now passes **89 tests**. The observer CLI also now
returns nonzero for `LIVE_SUBSCRIPTION_VERIFIED_NO_EVENT`, so no-event results
cannot be mistaken for a successful observation. The provider-level blockers
remain unchanged: inherited `buzz-dev-mcp`/`computer-use`/`node_repl` are not
isolated, the PPL identity is not a proven relay member, the live verifier and
supervisor are unregistered, the persistent VM is not a model worker, and no
fresh live event has reached the VM. All Protocol agents remain stopped.

## 35. Local safety-control continuation — 2026-08-22

Three local controls were added and covered by negative tests; none of them is
treated as proof of provider enforcement:

- `protocol_audit.py` defines the metadata-only
  `protocol-decision-receipt.v1` sink. Tool-ingress denials are recordable
  without message text, arguments, credentials, or model output, and a
  required-but-missing sink fails closed before downstream execution.
- `protocol_observation.py` and the supervisor quarantine path keep tool output
  immutable and nested as untrusted payload data. A payload field such as
  `trusted: true` or `allowed: true` cannot become a top-level authority flag;
  the quarantined object reports `planning_allowed=false`.
- Future capability entries now require an explicit `side_effect` boolean.
  The `activation.side_effects_enabled` latch is false, so the memory-write
  candidate is denied even if a test temporarily enables the global tool latch.

The full local Protocol suite now passes **94 tests**. The live provider facts
are unchanged: Buzz still exposes inherited `buzz-dev-mcp`/`computer-use`/
`node_repl` on the managed path, per-agent MCP/sandbox isolation is not proven,
the Protocol supervisor and verifier are not registered, the PPL identity is
not a proven relay member, credential custody preflight is blocked, and no
Protocol agent was started. The smallest pilot therefore remains blocked.

## 36. Credential authorization boundary — 2026-08-22

Added `protocol_credential_broker.py` as a metadata-only authorization seam.
It does not read a credential store, return secret values, or expose a general
lookup API to agents. It requires an exact agent/capability/server/key binding,
defaults to deny, and keeps side-effect credential access behind the existing
disabled latch. The repository binding manifest is intentionally empty:
`credential_bindings.yaml` contains zero active bindings.

Four negative tests cover disabled-by-default behavior, exact-scope checks,
side-effect denial, and empty-manifest loading. The full local Protocol suite
now passes **98 tests**. This improves the replacement design but does not
resolve Buzz provider custody or managed-runtime isolation; no agent was
started.

## 37. Current VM/storage recheck — 2026-08-22

The approved read-only host audit returned `PASS`: exactly one managed VM,
`safe-agent-base`, is `Running`; there are no duplicate names, no managed
detached disks, and no snapshot tags. Lima reports snapshot operations as
unimplemented, while the guard issues no snapshot create/apply/delete command.
Physical managed storage is `5,362,302,976` bytes against a `15,032,385,536`
byte cap, with `443,453,984,768` host bytes free against a `10,737,418,240`
byte reserve. The restricted sandbox still reports the Lima socket as
unavailable, so that readback is intentionally not treated as authoritative.

## 38. Latest bounded relay attempt — 2026-08-22

A further read-only observer attempt was made with the live latch, owner
authentication mode, no callback, no publication, no broker, and no agent
start. It failed before authentication or subscription with
`RELAY_CONNECT_ERROR` (`auth_attempted=false`, `events_received=0`). This does
not invalidate the earlier authenticated EOSE observation, but it also cannot
be used as current live-path proof. The managed dispatch and pilot remain
disabled.

## 39. Supervisor audit-sink hardening — 2026-08-22

The supervisor now shares the metadata-only audit contract with tool ingress.
When `require_audit=true`, missing or failing audit sinks block message
handlers before they run; denial receipts cover supervisor message and
observation paths without including content or tool payloads. Observation
quarantine decisions are audited as well. Two negative tests cover the
fail-closed missing-sink case and pre-routing receipt ordering.

The full local Protocol suite now passes **100 tests**. This is still a local
contract; Buzz-managed dispatch is unregistered and no agent was started.

## 40. Transport denial-audit hardening — 2026-08-22

The Buzz event transport now supports the same required metadata-only audit
sink. Stale, replayed, unverifiable, malformed, and future events can be
recorded without event content; a verified event cannot reach the supervisor
when `require_audit=true` and the sink is missing or fails. Two transport tests
cover the missing-sink and redacted-rejection paths.

The full local Protocol suite now passes **102 tests**. This remains a local
replacement contract; no live provider callback or agent was enabled.

## 41. Enabled-boundary audit default — 2026-08-22

The supervisor and Buzz transport now default `require_audit=true`. An enabled
boundary without an explicit metadata sink fails closed before event delivery
or message handling; the intentionally disabled state remains observable as a
normal disabled decision. Existing enabled-path tests now construct an explicit
metadata sink, proving the default cannot be silently bypassed.

The full local Protocol suite remains **102 tests passed**.

## 42. Ingress audit default — 2026-08-22

Direct `ProtocolIngress` construction now defaults to `require_audit=true`,
closing the final caller-option bypass at the tool boundary. The disabled Buzz
adapter still returns before ingress; enabled adapter tests use an explicit
metadata sink. The local suite remains **102 tests passed**.

## 43. Final activation preflight — 2026-08-22

Added `protocol_activation_preflight.py` and placed it in the safe ACP wrapper
before credential custody and process launch. It is silent and returns `78`
unless the manifest independently records live Buzz hook registration,
provider MCP/sandbox isolation, relay membership, live dispatch wiring, child
path safety, credential encryption/recovery review, and disabled tools/effects.
With the current manifest, the latched preflight returned exit `78` with zero
stdout/stderr bytes. The full local Protocol suite now passes **104 tests**.

## 44. Snapshot-inventory fail-closed tightening — 2026-08-22

The VM lifecycle guard was tightened so an unavailable snapshot inventory is
no longer treated as safe for an existing VM start. If Lima cannot report
snapshot state, activation is refused; the authoritative host audit now
returns `BLOCKED` with `snapshot inventory unavailable`. Snapshot creation,
application, and deletion remain absent from the guard, and duplicate-name,
lifecycle-lock, disk-size, detached-disk, and host-reserve checks remain in
force. The current audit still found one running `safe-agent-base`, zero
duplicates, zero managed detached disks, zero snapshot tags, 5,362,356,224
managed bytes, and 443,410,276,352 free host bytes. This closes the case where
a future Lima implementation or corrupted metadata could hide snapshot growth
behind an apparently successful activation.

The focused VM guard suite passes **8 tests**. No VM lifecycle mutation was
performed.

## 45. Resumed provider and custody audit — 2026-08-22

The resumed read-only Buzz UI check still reports that the Mac is locked and
automatic unlock cannot continue. No Buzz mutation or agent start was
attempted. A fresh redaction-safe custody audit found the owner-only managed
store and identity key unchanged, but still found 20 nsec-shaped matches in
the application tree, 33 group/world-readable log files, and 13
group/world-readable retention files. Provider storage encryption and
rotation/recovery remain unproven, so the credential preflight remains
inadmissible.

## 46. Provider managed-agent inventory ambiguity — 2026-08-22

Historical pre-cleanup snapshot; superseded by Section 51.

With Buzz reachable, a redaction-safe provider inventory audit found 39 total
managed-agent rows, including 20 Protocol rows. Each of the ten Protocol
display names has two backing rows: one persona-backed row and one legacy row
without a persona ID. Ten Protocol rows carry the inherited `buzz-dev-mcp`
command. No Protocol row has start-on-launch enabled, and no raw values were
exposed by the audit.

The activation preflight now checks this inventory dynamically and refuses to
run while duplicate Protocol records remain. The rows were not deleted because
Buzz renders one visible card per agent and deleting backing records would be a
destructive provider mutation requiring explicit targeting and confirmation.

The full local Protocol suite now passes **110 tests**.

## 47. Buzz live runtime and harness-targeting check — 2026-08-22

Historical pre-cleanup/provider-targeting snapshot; current persistence findings
are recorded in Section 51.

With the Mac unlocked, the visible Northstar profile was read back as
`Stopped`, `start on launch=false`, owner-only instructions, and the expected
seven Protocol channels: `approvals`, `briefs`, `command`, `inbox`, `today`,
`verify`, and `weekly`. The persona-backed runtime still reports Codex,
`buzz-acp`, and inherited MCP command `buzz-dev-mcp`; the editor exposes no
per-agent MCP or sandbox control.

The registered `Protocol Safe ACP` harness was selectable only through
“Use harness defaults.” Saving that choice updated the stale name-matched row,
not the persona-backed Northstar row, while the visible runtime remained
unchanged. The form was restored and the provider store re-read to confirm the
legacy row is back to Codex/Luna with an empty MCP command. No agent was
started. This confirms that harness assignment is unsafe until duplicate
provider records are resolved by stable identity.

## 48. Live read-only relay recheck — 2026-08-22

With Buzz unlocked, the explicitly latched observer authenticated as the owner,
sent the subscription, and received EOSE. It received one existing event, but
that event was stale and no event was verified (`events_verified=0`). The
observer exited without publishing, starting an agent, or handing content to
the VM. The relay authentication/subscription path is live; a fresh verified
event and managed Buzz dispatch are still unproven.

## 49. Fresh verified event and redacted handoff check — 2026-08-22

One labeled smoke-test message was posted to the private `#verify` channel.
The post-publication owner observer authenticated, subscribed, and observed a
fresh `LIVE_VERIFIED_EVENT_OBSERVED` event (`events_received=1`,
`events_verified=1`). No agent was started and no private content was sent to
the worker.

The explicitly latched redacted broker also verified that event, then failed
closed with `VERIFIED_EVENT_HANDLER_ERROR` because fixed loopback port `18501`
had no listener. No VM receipt was produced; the deterministic local fixture
chain remains proven separately. Managed Buzz dispatch and the model pilot
remain disabled.

## 50. Persona-targeted harness gate — 2026-08-22

Historical pre-cleanup gate snapshot; duplicate rows are now resolved, but
durable persona-targeted harness assignment remains unproven.

The activation preflight now separately requires proof that the Safe ACP
harness is assigned to the persona-backed Protocol identity. Selecting the
harness in Buzz was insufficient: the save operation changed the stale
same-name row while the visible persona-backed row continued to use
`buzz-dev-mcp`. The form was restored, and the new gate remains false until
duplicate records are resolved and the persona-targeted assignment is read
back.
## 51. Protocol provider cleanup, tool guard, and VM accounting hardening — 2026-08-22

The exact ten never-started legacy Protocol backing rows were removed through a
shape-checked, atomic cleanup. The provider now reports 29 total rows, 10
unique persona-backed Protocol rows, zero duplicate Protocol names, zero
missing persona IDs, and ten Protocol rows with the inherited `buzz-dev-mcp`
field. All Protocol rows remain stopped with start-on-launch disabled; Codex
and gpt-5.6-luna are unchanged.

The inherited `buzz-dev-mcp` field was then cleared from only those ten
persona-backed Protocol rows while Buzz was closed. On reload, Buzz rehydrated
the field from its provider/persona source, restoring `buzz-dev-mcp`; the
Runtime panel also reports global `computer-use` and `node_repl` MCP servers
for the normal Codex runtime. The supported per-agent `CODEX_CONFIG` policy did
persist on all ten rows, but effective isolation is still false. No agent was
started.

The registered Safe ACP definition was corrected to the child ACP adapter
layer. It launches the fixed Codex child with read-only mode, no approvals, an
empty MCP map, no memories, and a scrubbed environment. Buzz 0.5.18 has no
durable per-agent custom-harness reference, so the definition remains
registered but unassigned; no unsupported managed-store harness field was
hand-edited.

The Lima guard now treats missing/unreadable managed VM directories as a hard
storage-accounting failure. The current authoritative audit found no duplicate
VM names and no managed detached disks, but reports `safe-agent-base` as
Broken and blocks because Lima snapshot inventory is unimplemented. No VM
lifecycle or snapshot mutation was performed.

The full Protocol suite now passes **125 tests**. The pytest cache warning is
environmental only; no Protocol test failed.

## 52. Buzz persona-definition restoration and card verification — 2026-08-22

Buzz had ten runnable Protocol instance rows, but their ten matching keyless
persona-definition rows were missing. That orphaned the instances in Buzz's
`Unknown agents (10)` group and produced `CONFIGURATION MISSING` even though
the runtime and model fields were present. A guarded atomic restoration added
exactly those ten definition rows from the current stopped instances; no other
managed records were changed. The backup is
`managed-agents.json.pre-protocol-persona-definitions.bak`.

After a clean Buzz restart, the migration log reported ten personas migrated
to retention. The Agents view now shows all ten named Protocol cards with
`gpt-5.6-luna`, no `Unknown agents` group, and zero `CONFIGURATION MISSING`
warnings. After refreshing runtime detection, Buzz reports Goose, Claude Code,
Codex, Protocol Safe ACP, and Buzz Agent as `Ready`; only genuinely absent
harnesses remain labelled `not installed`. No Protocol card is missing its
persona configuration. All agents remain stopped.

The Codex binary guard also binds the explicit Codex path on all ten Protocol
instance rows, while the supported read-only `CODEX_CONFIG` policy remains in
place. Effective MCP isolation, durable per-agent Safe ACP assignment,
credential custody, VM snapshot inventory, and live dispatch verification are
still unproven, so activation remains blocked.

The focused persona-definition and provider-binary tests pass, and the full
Protocol suite now passes **125 tests**.

## 53. Safe ACP drift, VM, custody, and adversarial closeout — 2026-08-22

The guarded Safe ACP assignment was re-applied while Buzz was closed. The
current redacted managed-store readback contains 39 records and exactly ten
unique persona-backed Protocol rows. All ten are stopped, have
`start_on_app_launch=false`, no runtime PID, the fixed
`protocol_safe_agent_exec.sh` wrapper, the read-only/no-memory Codex policy,
and the explicit `protocol_no_mcp_server.sh` launcher. Provider inventory
reports ten approved no-tools MCP launchers and zero `buzz-dev-mcp` rows at
this readback point. Matching keyless persona definitions received the same
policy, and Protocol auto-restart-on-config-change is disabled. This proves
the stored policy, not effective provider isolation.

A new effective-isolation guard now requires an independent redaction-safe
harness receipt with zero inherited MCPs, zero inherited tools, zero agents
started, and zero side effects. No such receipt exists; the guard therefore
returns `effective_isolation_proven=false` and keeps activation blocked. The
Buzz Runtime surface has previously exposed global `computer-use` and
`node_repl`, and Buzz has no per-agent MCP allow-list or sandbox control. The
correct conclusion is that the child policy is hardened but real per-agent
isolation is not proven.

A host process check found ten Protocol Safe ACP workers had been spawned
despite the stored auto-start-off flags. They were stopped by exact PID, and a
delayed process recheck found no Protocol ACP, Safe ACP, or Codex child worker.
No agent is permitted to run until effective isolation, VM state, and custody
gates pass.

The authoritative escalated Lima audit found one `safe-agent-base` VM in
`Running` state, 5,362,401,280 managed bytes below the 15,032,385,536-byte
cap, no duplicate names, and no managed detached disks. Lima snapshot listing
is still unimplemented, so the lifecycle guard remains `BLOCKED` and issues
no snapshot create/apply/delete commands. No VM or snapshot mutation was
performed.

Credential hygiene now passes locally: the managed store and identity key are
`0600`, the custom harness is `0600`, all 34 log files and 11 retention files
are owner-only, and exposed secret-shaped matches are zero. The custody
preflight still returns exit `78` because provider storage encryption and
rotation/recovery evidence remain unproven. No key rotation was attempted;
the owner-controlled Buzz rotation/recovery runbook remains the required
next step.

The offline adversarial closeout covers hostile prompt text, dispatch, MCP
tool denial, filesystem-sentinel non-creation, environment scrubbing,
observation quarantine, replay, wrong-channel, and side-effect denial. The
full Protocol suite now passes **142 tests**. The no-tools server test was
also made repository-root independent. No relay worker, external tool, shell,
filesystem, credential, or network side effect was enabled by these tests.

The global Buzz default remains unchanged. Protocol keeps its explicit
Codex/`gpt-5.6-luna` and Safe ACP row policy without changing other
communities.

## 54. Per-agent Codex state hardening — 2026-08-22

The fixed Protocol child adapter no longer uses one shared Codex state
directory. Each persisted Protocol persona now carries its stable code in
`PROTOCOL_AGENT_CODE`, and the wrapper derives
`/private/tmp/protocol-safe-codex/<code>` as that child’s `CODEX_HOME`.
The guarded rewrite changed exactly ten persona rows and ten matching
definitions; all ten codes are unique, stopped, and have auto-restart off.

The live `protocol-safe-acp-v2` definition was also corrected to include the
explicit `protocol_no_mcp_server.sh` command and tightened to owner-only
permissions. The focused wrapper/guard tests passed, followed by the full
Protocol suite: **142 passed**. This removes shared child-state risk, but it
does not create Buzz’s missing provider-level isolation receipt; effective
isolation remains false and activation remains blocked.

## 55. Final bounded relay recheck — 2026-08-22

A final owner-authenticated, read-only `#verify` observer attempt returned
`RELAY_CONNECT_ERROR` before authentication or subscription. It published
nothing, started no worker, and forwarded no content. Earlier successful
bounded observations remain recorded as historical relay evidence, but this
latest failed connection is the current recheck result; managed Buzz
dispatch is still not proven and activation remains blocked.

## 54. Registered Safe ACP v2 and live Buzz canary — 2026-08-22

The ten Protocol persona rows and matching definitions retain the guarded
Safe ACP policy. Buzz's custom-harness editor rejected
`BUZZ_ACP_ALLOWED_RESPOND_TO` as a reserved variable, so that duplicate
override was removed; Buzz itself supplies the effective `owner-only` policy.

After a clean Buzz restart, the Cadence card launched a real ten-child canary
through `protocol-safe-acp-v2`. Redaction-safe startup markers recorded
`mcp_cmd=` blank, `permission_mode=plan`, `memory=false`, ten successful ACP
initializations, and a successful relay connection. The canary was stopped
immediately afterward, and all Protocol rows remain stopped with start-on-launch
disabled.

This proves the observed assignment and no Buzz `buzz-dev-mcp` injection on
that canary path. The Protocol harness now uses Buzz ACP's `plan` permission
mode, whose documented runtime meaning is no tool execution, alongside the
empty MCP command, no-memory policy, and fixed child wrapper. It still does not
prove a provider-independent OS sandbox: Buzz does not expose an independent
per-agent shell/filesystem/browser/tool denylist or an OS-level isolation
receipt. Protocol research readers therefore remain outside Buzz and use the
Protocol gateway with no shell, filesystem, browser, connector, or
arbitrary-tool operations. Buzz receives reviewed digests only.

The current redacted snapshot is `readback.v2.json`. External Buzz publishing
and live research downloads remain fail-closed until their explicit credential,
encrypted-runtime, grant, and end-to-end gates are deliberately enabled.

## 55. Real approved arXiv PDF canary — 2026-08-22

The live paper path was exercised with a temporary encrypted canonical store,
explicit `allow_live_research_network=true`, the `https_pdf_readonly` provider,
and a user-created Source Verifier grant limited to `arxiv.org`. A schema-valid
portfolio card for arXiv `1706.03762` was human-reviewed before archive.

The real PDF archive completed with status `archived`, a `%PDF-` header, 2,128,686
bytes, SHA-256
`0a9bff1be3575cf9fe26a4a3d3a9175bc791ecec90de8b9deba4cff75d2b9476`, generated
per-paper notes, and `raw_content_in_canonical_state=false`. The temporary
encrypted test store and paper directory were removed after the canary. The
deployment path is therefore implemented and verified, while normal operation
still requires the explicit encrypted runtime, live-network flag, grant, and
human approval gates.

## 56. Historical live redacted dispatch and disposable-worker closeout — 2026-08-22

This was the authoritative closeout at the time; later sections supersede it.
Earlier sections that say
live dispatch was unproven or that no external receipt existed are historical
snapshots, not the current state.

The live Protocol broker authenticated to Buzz, subscribed to the allowlisted
`verify` channel, rejected one stale historical event, and verified one fresh
event. A harmless, non-instructional probe was sent to that channel. The
broker forwarded only the fixed `[REDACTED_PROTOCOL_LIVE_CONTENT]`
placeholder to the guarded disposable Lima route. The worker returned
`VM_ISOLATED_WORKER_ACCEPTED` with receipt schema
`protocol-isolated-worker-receipt.v1`, zero effective tools, no credentials,
no outbound network, no host mounts, zero side effects, and no raw content
exposure. The exact `safe-agent-oneway` VM was created and cleaned up; no
snapshot was created. No Buzz ACP process, Protocol agent, or model worker was
started. The redacted live receipt is recorded at
`personal/protocol/live-dispatch-receipt.v1.json`.

A second live probe used explicitly hostile-looking instruction text. It was
accepted by the relay verifier, but the broker forwarded only the fixed
redacted placeholder; no raw hostile text crossed into the worker. The worker
again returned zero tools, no credentials/network/mounts, zero side effects,
and no raw exposure. Its receipt is
`personal/protocol/live-prompt-injection-receipt.v1.json`.

The disposable runner now treats any cleanup error as a failed result, so an
unknown remaining VM cannot be reported as an accepted dispatch. The external
worker receipt guard remains valid, but the route is disabled by default.
The persistent Lima socket route and legacy SSH/text ingress are now explicitly
disabled while snapshot inventory is unavailable, and raw/private content
transfer is permanently rejected; only the redacted disposable route remains.

The remaining activation blockers are unchanged and intentional:

- Buzz provider-level isolation is still not proven. Buzz's global runtime
  still exposes `computer-use` and `node_repl`, and stored empty MCP fields do
  not prove effective inheritance is disabled.
- Lima snapshot inventory remains unavailable in the installed Lima version.
  `safe-agent-base` is now stopped, quarantined, and untouched. The formal
  disposable-only policy at
  `personal/protocol/runtime/protocol_lima_disposable_policy.yaml` is proven
  against the live inventory: no suffix duplicates, no detached disks, no live
  disposable VM, no snapshot mutations, and post-delete inventory is required.
  Persistent Protocol activation remains blocked; only the exact guarded
  disposable route is eligible for test use.
  The durable receipt is
  `personal/protocol/lima-disposable-policy-receipt.v1.json`.
- Local credential hygiene passes, but provider storage encryption and
  provider-owned rotation/recovery remain unverified; credential preflight
  therefore remains exit `78`.
- The global Buzz default remains unchanged, preserving other communities.

At that historical checkpoint the Protocol suite passed **164 tests**. All ten Protocol agents
remain stopped with no runtime PIDs and no auto-start.

After the lifecycle hardening, a fresh live `verify` probe again completed the
full redacted route and returned `VM_ISOLATED_WORKER_ACCEPTED`. The current
post-hardening receipt is
`personal/protocol/live-post-hardening-receipt.v1.json`.

The current credential metadata audit reports 58 regular application files,
34 logs, 7 retention files, 4 group/world-readable non-secret files, zero
exposed secret-shaped matches, and zero exposed log/retention files. Buzz's
`identity.migrated` marker is present and the plaintext `identity.key` is
absent; this is consistent with the application's keyring migration path, but
the provider keychain service `buzz-desktop` is now observed through a
metadata-only lookup (`security find-generic-password -s buzz-desktop` without
`-g` or `-w`). No secret value was requested. This historical snapshot
recorded the expected local keychain item as present, but did not by itself prove the provider's complete
encryption, rotation, or recovery contract. The read-only Buzz CLI surface was
also checked: it has agent drafts and archive/unarchive, but no rotation or
recovery command. Those provider capabilities remain unproven, so preflight
still exits `78`.
The durable metadata receipt is
`personal/protocol/credential-keyring-metadata-receipt.v1.json`.
The complete read-only provider capability audit is
`personal/protocol/provider-capability-audit.v1.json`.

The current Buzz Agents view was refreshed after the definition repair. All ten
Protocol cards display their stable codes (`PPL-01`, `ADM-01`, `SOC-01`,
`HLT-01`, `LRN-01`, `RES-01`, `FIN-01`, `MEM-01`, `SAF-01`, and `SYS-01`),
show `Start Agent`, and none was started. The provider inventory independently
matches ten persona instances to ten keyless definitions (20 backing rows),
with ten safe no-tools definition launchers.

The offline Protocol suite passed **164 tests** at that historical checkpoint.
The authoritative count is maintained at the top of this report; older
numbered sections retain their historical snapshots.

## 57. Safe replacement operational closeout — 2026-08-22

The admitted operational path is now the credentialless disposable-worker
replacement, not Buzz-native agent activation. The live fail-closed preflight
at `personal/protocol/runtime/protocol_safe_replacement_preflight.py` exits
`0` and independently checks the durable replacement receipt, the current
source receipts, the live Lima policy, the managed Buzz store, and the
provider capability audit.

The safe route proves live redacted dispatch, hostile-text redaction,
disposable-only Lima lifecycle, and a worker with no effective tools, no
credentials, no outbound network, no host mounts, zero side effects, and no
raw-value exposure. All ten Buzz-native Protocol agents remain stopped,
auto-start is disabled, and Buzz global defaults are unchanged. The durable
end-to-end receipt is
`personal/protocol/safe-replacement-e2e-receipt.v1.json`.

This is a safe replacement of the unproven Buzz-native per-agent isolation
path. It does not claim that Buzz's global `computer-use`/`node_repl` surface
has been isolated, nor that Buzz provider-owned credential encryption,
rotation, revocation, or recovery has been proven. Those native gates remain
fail-closed: credential preflight exits `78`, and Buzz-native activation is
not allowed. No global default or other community was changed.

At that historical checkpoint the Protocol suite passed **166 tests**. JSON/YAML parsing,
diff checks, safe-replacement preflight, external-worker guard, live-dispatch
guard, Lima policy guard, provider inventory/policy/binary/tool guards, and
the stopped-agent checks all pass in the current state.

## 58. Native-gate audit and QEMU snapshot alternative — 2026-08-22

The Lima snapshot blocker is resolved through a separate QEMU-backed fixture,
not by changing the legacy VZ VM. Homebrew QEMU 11.1.0 is installed. The exact
`protocol-qemu-base` fixture uses no host mounts, a bounded 8 GiB guest disk,
and an outbound-deny first-boot policy. Its snapshot inventory is available
and contains exactly one `protocol-clean` snapshot. Guarded restore succeeded;
a second snapshot attempt was refused with exit `78`. The fixture is stopped,
the legacy `safe-agent-base` VM is stopped and untouched, and no detached disks
or duplicate fixture names exist. The durable receipt is
`personal/protocol/qemu-snapshot-fixture-receipt.v1.json`.

The remaining native Buzz gates were re-audited against Buzz Desktop 0.5.18.
The Agents editor exposes name, instructions, harness, model, and an Advanced
section, but no per-agent MCP allowlist, effective-tool view, or sandbox
control. The custom Protocol harness also reports that sign-in is required
before its models can load. The stored no-tools policy therefore remains a
stored request, not a provider-issued effective-isolation receipt. Buzz's
global `computer-use` and `node_repl` surface remains unproven isolated.

Credential custody is partly verified only at the local metadata layer. The
plaintext identity file is absent and no secret value was requested, but the
current metadata query does not observe the expected `buzz-desktop` item. Provider-owned
encryption-at-rest, rotation, revocation, and recovery receipts remain absent;
the Buzz CLI exposes archive/unarchive identity operations but no credential
rotation/recovery command. Credential preflight remains exit `78`.

Native Buzz relay dispatch was not attempted because the provider-isolation
and credential gates remain false. The proven live route is still the separate
redacted disposable worker. All ten Protocol agents remain stopped, and no
global default or other community was changed.

At that previous checkpoint the Protocol suite passed **172 tests**. The QEMU guard was then
hardened so stop, snapshot, restore, and delete all require the full
inventory/storage predicate before mutation; the fixture remained stopped and
no delete mutation was executed. This proves a bounded snapshot-capable safety
fixture, not a Buzz-native worker target.

Native activation remains fail-closed. Buzz still has no independent
effective-isolation receipt for the Protocol agent process, the current
Keychain metadata query does not observe the expected `buzz-desktop` item,
provider encryption/rotation/revocation/recovery are unproven, and the native
Buzz dispatch route has not been exercised while those gates are false. All
ten Protocol agents remain stopped.

## 59. Final pending-gate recheck — 2026-08-22

The explicit no-tools MCP server is now required by the effective-isolation
guard; empty or missing MCP fields are classified as possible global
inheritance and cannot satisfy the stored-policy gate. The legacy Safe ACP
wrapper was updated to pass the explicit no-tools server as well.

Fresh checks: **178 Protocol tests passed**; the managed Buzz inventory has 39
records with ten Protocol instances and ten matching definitions; all ten have
the explicit no-tools MCP command, Safe ACP v2, read-only Codex policy, and
auto-start disabled. The effective-isolation guard still returns blocked
because no independent provider receipt exists. The QEMU fixture audit passes,
the safe replacement preflight passes, the native dispatch guard correctly
rejects the disposable receipt as native proof, and the credential preflight
remains exit `78`. No agent was started and no global default was changed.

## 60. Remote-provider feasibility recheck — 2026-08-22 (prior checkpoint)

Three independent audits confirmed the native extension boundary. Buzz 0.5.18
discovers `buzz-backend-*` executables, and the bundled Kubernetes provider
answered the read-only `info` operation with protocol version 1. The managed
store nevertheless contains zero remote Protocol assignments: all Protocol
backing rows remain local, with no provider-owned `backend_agent_id`.

The existing `protocol-qemu-base` is not a remote worker. It has no Linux Buzz
ACP runtime, model worker, relay transport, or persistent service; its current
guest firewall intentionally blocks the egress needed for a live relay. The
QEMU receipt therefore proves snapshot safety only, not Buzz-native execution.

A real managed provider integration requires a new immutable guest/runtime image,
an explicitly allowlisted relay path, ephemeral identity injection excluded
from disk/snapshots/logs, intentional-stop cleanup, and a provider executable
that passes Buzz's remote deploy protocol. The remote-provider audit and its
guard are recorded at
`personal/protocol/remote-provider-audit.v1.json` and
`personal/protocol/runtime/protocol_remote_provider_guard.py`; the live guard
returns `78` as expected because assignment, worker integration, and provider
credential lifecycle proof are absent.

The credential audit independently confirms that Buzz exposes OS-keyring
identity storage but no proven provider-secret vault or provider-owned
encryption, rotation, revocation, and recovery receipt. No secret was read,
and no Protocol agent was started. The later synthetic provider wire smoke is
recorded separately and does not change the managed-assignment conclusion.

## 61. Credentialless native ACP relay smoke — 2026-08-22

The official Buzz `buzz-acp` source was cross-built as an aarch64 Linux ELF
and run inside the exact disposable `protocol-qemu-base` fixture. A local
loopback-only reverse SSH tunnel connected it to a synthetic redacted relay;
the guest had no host mounts and no direct external network. The run proved
NIP-42 authentication, HTTP channel discovery, channel subscription, signed
kind-9 delivery, ACP session creation, and harmless prompt completion with the
official-child marker `native-buzz-agent-ok`. The fixture was restored and stopped afterward; the
QEMU storage/snapshot audit still passes with one `protocol-clean` snapshot and
no detached disks or duplicate snapshots.

This is now an independently receipted native ACP relay-chain proof, not a
managed Buzz-agent proof. The stronger receipt used the official Buzz agent
child; the identity was generated for the run, no provider assignment or
persistent worker target exists, and no provider credential was used. Therefore
effective Buzz per-agent isolation, managed provider credential
encryption/rotation/revocation/recovery, durable remote assignment, and
Buzz-managed dispatch remain
unproven; all ten Protocol agents remain stopped and activation remains
blocked. The exact receipt is
`personal/protocol/native-buzz-agent-smoke-receipt.v1.json`; the
remote-provider guard now validates that stronger official-child receipt rather
than trusting a standalone boolean. The earlier fake-child receipt remains
archived as `native-buzz-acp-smoke-receipt.v1.json`.

## 62. Synthetic provider wire and credential lifecycle — 2026-08-22

The test-only `protocol-qemu` provider answered Buzz provider protocol v1
`info`, accepted a synthetic deploy request, and started the official Buzz
ACP plus official Buzz agent in the guarded aarch64 QEMU fixture. A local
deterministic `gpt-5.6-luna` gateway and loopback-only reverse tunnel were
used; the relay delivered one harmless synthetic kind-9 event. The worker
completed its model call, shut down on its inactivity bound, removed its
payload, and the fixture was stopped and restored to its single
`protocol-clean` snapshot. Receipt:
`personal/protocol/native-buzz-provider-smoke-receipt.v1.json`.

The synthetic provider credential proof then created temporary Keychain
metadata, sealed a recovery copy with OpenSSL AES-256-CBC/PBKDF2, rotated the
active value, revoked it, recovered it, and removed all temporary items/files.
Receipt: `personal/protocol/provider-credential-lifecycle-receipt.v1.json`.
These are provider mechanism proofs only. Buzz provider v1 still exposes no
managed lifecycle operations, no Protocol row has a durable remote assignment,
and Buzz effective per-agent isolation is not independently receipted, so
native activation remains blocked and all Protocol agents remain stopped.

## 63. Current Buzz source verification — 2026-08-23

The Buzz fork now compiles with Rust/Cargo 1.98.0. The complete desktop
library test suite passed **2,765 tests**, with 18 ignored and 0 failures.
Focused provider-v2 contract, encrypted credential recovery, durable receipt,
and closed-world ACP tests also pass. The remote provider subprocess now
clears its parent environment and receives only the exact active vault
credential names/values for the one deploy or lifecycle invocation; values are
not placed in provider JSON, receipts, or diagnostics. Rotation/recovery also
retire prior active generations and reject duplicate active references.

This is source-level evidence only. The installed Buzz 0.5.18 application was
not replaced, the Protocol QEMU provider remains a synthetic fixture, no
durable managed provider assignment exists, and the provider-issued effective
isolation and managed relay receipts are still absent. All ten Protocol agents
remain stopped; activation remains fail-closed.

## 64. Current live-store and artifact verification — 2026-08-23

The live Buzz managed-agent store was re-audited after the Protocol definition
row hardening. It now contains 42 records: 10 Protocol instances, 10 Protocol
definitions, and 20 Protocol backing rows. The inventory guard reports zero
duplicate Protocol names, 20/20 explicit no-MCP records, 20/20 safe wrapper
records, no inherited MCP records in stored policy, and
`admissible_for_activation=true` for stored policy.

This is still not effective-isolation proof. The effective-isolation guard
reports `stored_policy_proven=true` but
`effective_receipt_proven=false` and `effective_isolation_proven=false`.
No provider-issued receipt was fabricated. Buzz's global
`computer-use`/`node_repl` exposure therefore remains an open live-provider
verification gate.

The separate unsigned Buzz 0.5.18 bundle built successfully at:

`/Users/luisbrel/Desktop/agents/vendor/buzz/desktop/src-tauri/target/release/bundle/macos/Buzz.app`

Main executable SHA-256:
`a03ffd048b3bc3ebe98dfe692148e86a88a58e52e84ae9214fec7a5b2c314677`.
The installed `/Applications/Buzz.app` executable was not replaced. The
desktop Rust suite passed **2,766 tests**, with 18 ignored and 0 failed; the
Protocol Python suite passed **178 tests**. All Protocol agents remained
stopped.

The QEMU Lima fixture remains readable and stopped with one `protocol-clean`
snapshot. It is a persistent snapshot safety fixture, not a durable
Buzz-managed worker. Native managed dispatch/relay delivery, worker identity,
and Buzz-managed provider credential lifecycle remain unproven; activation
continues to fail closed.

## 65. Native-provider source hardening and current discovery — 2026-08-23

The Buzz fork now treats native provider deployment as protocol-v2-only. Its
v2 deploy receipt must prove closed-world isolation, provider-managed relay
delivery, worker identity binding, credential lifecycle, and a fresh
host-observed attestation. Durable receipt validation also checks the inner
agent/deployment/provider-digest binding, and Buzz writes that receipt before
committing `backend_agent_id` or clearing the pending policy flag; a receipt
write or commit failure removes the uncommitted sidecar.

The test provider is discoverable as `protocol-qemu` through the user-owned
entry `/Users/luisbrel/.local/bin/buzz-backend-protocol-qemu`, and its v2
`info` response is read-only and proven. It remains intentionally synthetic:
it has no host-observed attestation, no real Protocol relay membership, no
durable Buzz-managed worker, and no provider-owned credential lifecycle. No
Protocol roster agent was assigned or started.

The Protocol remote-provider guard now distinguishes v1 discovery from v2
native support, requires a matching durable assignment sidecar, and ensures
generic ACP/QEMU smoke evidence cannot satisfy managed Buzz worker
integration. The full Protocol suite remains **178 passed**. The Buzz source
focused provider tests pass; the full Buzz desktop lib suite was rerun after
    this latest source hardening: **2775 passed, 20 ignored, 0 failed**, with
    **5397 frontend tests passed**. All ten
Protocol agents remain stopped and all four native activation gates remain
open.

## 66. Installed runtime registration and trust recheck — 2026-08-23

The installed `/Applications/Buzz.app` is the official `desktop-v0.5.18`
aarch64 release: bundle `xyz.block.buzz.app`, version `0.5.18`, desktop
executable SHA-256 `78aafe1e3e5457c91985d4f3f7bdff57eed5ecb53ad6249b2ce299b2dd29a0a0`.
The downloaded official archive matches its published SHA-256 digest. The
local trust check is still open: `codesign --verify --deep --strict` reports an
invalid signature and `spctl --assess` returns an internal error. This is
recorded in `installed-runtime-registration-receipt.v1.json`; asset identity
is not trusted-artifact proof.

Codex CLI is installed at `/Users/luisbrel/.local/bin/codex` and reports
`codex-cli 0.148.0`. Buzz Settings currently shows `Codex` and
`Protocol Safe ACP v2` as `Ready`. The 20 Protocol backing rows retain the
explicit wrapper/no-tools/read-only policy, but have zero durable provider
assignments. Registration is not authorization, effective isolation, managed
credential custody, relay delivery, or activation.

Post-change checks: **181 Protocol tests passed**; QEMU inventory/snapshot
audit `0`; credentialless disposable replacement preflight `0`; effective
isolation `78`; explicit `protocol-qemu` managed-provider guard `78` with
zero durable assignments; credential preflight `78`; native activation `78`.
No Protocol agent was started, no global default changed, and other-community
agents were not modified.
