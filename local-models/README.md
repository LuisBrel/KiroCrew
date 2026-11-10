# Local Models

Local Models owns the private local-model lifecycle that used to require a
KiroCrew core fork. KiroCrew reaches the local provider through its configured
ACP harness, Claude Code, at:

```text
http://127.0.0.1:8199/v1
```

The app ships the loopback supervisor, route-level load/unload controls, aliases, idle TTL,
heavy-model memory policy, diagnostics, CLI, and bounded logs. It does not own
KiroCrew sessions, provider selection, approvals, credentials, or model weights.

The harness setting belongs to KiroCrew Core, not this app. Both
`agent.acp_backend` and `agent.member_acp_backend` must be `claude` for dashboard
sessions and crew-member sessions to use the same Claude Code path.

The machine-local router keeps reasoning enabled for every route that exposes
it. Its default `auto` profile leaves model-native effort and early exit intact
and sends a bounded 1,024-2,048-token thinking budget. Gemma uses its On/Off
control, Solstice and Bonsai retain their template-selected depth, and
Nemotron uses template thinking. The optional `high` profile forces the
model-specific high setting. LFM exposes no reasoning control, so it remains a
tool-use model rather than being mislabeled as reasoning-capable.

LM Studio keeps the dedicated LFM 2.5 2.6B background worker resident beside at
most one foreground LM Studio model. Foreground requests preempt a running
background turn, and background work starts only while the user is idle, so
KiroCrew maintenance cannot unload the chat model or make the next chat pay for
a cold model load.

## Runtime locations

- App source: the installed `local-models` app directory.
- App runtime: `${KIROCREW_HOME:-$HOME/.kiro/crew}/apps/local-models/data/runtime`.
- Shared models: the existing `$HOME/models` tree.
- Supervisor: `127.0.0.1:8199`.
- Active model servers: loopback ports 8095, 8097, and 8098.

The runtime directory is copied from the app bundle by the service installer and
keeps logs and pidfiles only. Model files, oMLX, MTPLX, and llama.cpp remain
outside the app.

## Service

The app can monitor and start the supervisor as part of its backend. On macOS,
the owner can additionally install the stable LaunchAgent:

```bash
bash setup/install-service.sh
launchctl print "gui/$(id -u)/com.luisbrel.kirocrew-local-models"
```

`setup/uninstall-service.sh` stops and removes the service while preserving
runtime logs. `--stop-only` stops it without removing the generated plist.

## CLI

```bash
qwenctl status
qwenctl ensure lightning
qwenctl unload solstice
qwenctl ensure solstice-q6
qwenctl ensure thinklite
qwenctl stop all
qwenctl doctor --check
qwenctl logs 80
```

`qwenctl` defaults to the app runtime directory and can be redirected with
`QWEN_WORKSPACE`.

Server health is not model readiness. Status reads oMLX's route-level residency
data, and `ensure` blocks until the exact requested model is loaded. `unload`
frees one oMLX route; `stop` stops owner processes. Lifecycle actions are
serialized, so a late stop confirmation cannot kill a newer server generation.
The shared oMLX process serves Bolt, Lightning, Qwen3.6 oQ4e MTP, Occamy oQ6e
MTP, and the Q4 and Q6 Solstice weights as independent routes. It keeps up to
two compatible routes resident, subject to a 72 GB default weight budget, so
two chats can use different models without one evicting the other. A third
route unloads only the idle least-recently-used weight. An in-flight request is
never killed. If active routes temporarily consume the remaining budget, the
new request enters a bounded capacity queue and loads after one finishes. Status
shows resident route/byte use, free capacity, active leases, and queued
admissions; impossible routes return an explicit capacity error.

The machine-local router also exposes Qwen3.8 Flash Next (`q3_k_xl`, roughly
91 GB) through LM Studio. That checkpoint is deliberately exclusive: it waits
for active Local Models requests to finish, blocks new local-model calls while
it owns memory, releases the oMLX owners, and then begins its longer cold load.

The Qwen3.6 route is the `Jundot/Qwen3.6-35B-A3B-oQ4e-mtp` mixed-precision MLX
checkpoint at immutable Hub revision
`9a6caf2bc51145732b607aac8cd68ff915357439`. It includes the vision encoder and
embedded MTP head. Its native context is 262,144 tokens. The route pins the
model card's generation defaults (`temperature=1.0`, `top_p=0.95`,
`top_k=20`), enables template thinking with a bounded 2,048-token budget, and
enables native adaptive MTP rather than DFlash.

The Occamy route is the `qinghuali/Occamy-1.0-oQ6e-mtp` community MLX build at
immutable Hub revision `a449af1e4d2de20489d317f48fa05a5d27a8bd42`, derived from
the full-parameter `Accio-Lab/occamy-1.0` agentic co-work fine-tune. It preserves
Qwen3.6's 262,144-token context, vision tower, and embedded MTP layer. The route
uses the upstream sampling defaults, a bounded 2,048-token thinking budget, and
adaptive MTP depth 3; visual MTP remains off because the community card does not
validate image input through the speculative path.

The Thinklite route is a dedicated `mlx_vlm` server on loopback port 8098. It
serves the affine 4-bit MLX conversion at
`$HOME/Models/llm/thinklite-27b-mlx-4bit` and uses the MTP head extracted from
the same Thinklite release at `$HOME/Models/llm/thinklite-27b-mtp-4bit`.
The route uses a 65,536-token KV cache, native MTP block size 3, and one
inference slot. Its automatic prefix cache is bounded to 4 GB in memory and
4 GB on disk so Claude Code can reuse the large system/tool prefix between
turns. It is separate from the existing LM Studio GGUF route so the known-good
Q4_K_M model remains available.

The shared oMLX owner defaults to a one-hour idle TTL so a short pause does not
discard its warm model memory and prompt cache. Override it with
`QWEN_IDLE_TTL_OMLX_SECONDS`; `0` pins the owner until an explicit unload. The
Local Models page can change the shared-oMLX and Bonsai intervals live; saved
values are written to `idle_ttl.json` in the app runtime and survive service
restarts. Bonsai keeps the ten-minute global TTL because it reloads quickly. It
runs MTPLX's vendor-recommended `turbo` profile, which
preserves long-context memory safety while using its faster verified decode
kernels. `qwenctl stop all` waits up to 360 seconds because Metal
teardown can be slow; override with `QWEN_STOP_TIMEOUT_SECONDS`.
