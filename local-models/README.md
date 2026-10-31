# Local Models

Local Models owns the private Qwen-family lifecycle that used to require a
KiroCrew core fork. KiroCrew reaches the Qwen provider through its configured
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

The machine-local router gives reasoning-capable local models a fixed high
thinking profile because KiroCrew does not expose an effort control for these
custom Claude ids. Gemma uses its Off/On switch, Bonsai maps high to `xhigh`,
Solstice maps high to its own L7 mode, Qwen/Flash and Nemotron use template
thinking, and LFM remains thinking-off because it exposes no reasoning control.
Set `LOCAL_MODELS_REASONING_DEFAULT=off` for the router process to disable local
thinking globally without changing KiroCrew.

## Runtime locations

- App source: the installed `local-models` app directory.
- App runtime: `${KIROCREW_HOME:-$HOME/.kiro/crew}/apps/local-models/data/runtime`.
- Shared models: the existing `$HOME/models` tree.
- Supervisor: `127.0.0.1:8199`.
- Required model servers: loopback ports 8090, 8095, and 8097.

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
The shared oMLX process serves Bolt, Lightning, and Solstice as independent
weights. Before it loads a requested route, it unloads the other two routes so
all three cannot consume memory at once; an in-flight sibling request blocks
that eviction instead of being killed.

Flash-Next and the oMLX owner default to a one-hour idle TTL so a short pause
does not discard their warm model memory and prompt cache. Override them with
`QWEN_IDLE_TTL_FLASH_SECONDS` and `QWEN_IDLE_TTL_OMLX_SECONDS`; `0` pins the
owner until an explicit unload. Bonsai keeps the ten-minute global TTL because
it reloads quickly. It runs MTPLX's vendor-recommended `turbo` profile, which
preserves long-context memory safety while using its faster verified decode
kernels. `qwenctl stop all` waits up to 360 seconds because Metal
teardown can be slow; override with `QWEN_STOP_TIMEOUT_SECONDS`.
