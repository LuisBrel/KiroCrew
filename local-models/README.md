# Local Models

Local Models owns the private Qwen-family lifecycle that used to require a
KiroCrew core fork. KiroCrew reaches the Qwen provider through its configured
ACP harness, Claude Code, at:

```text
http://127.0.0.1:8199/v1
```

The app ships the loopback supervisor, load/unload controls, aliases, idle TTL,
heavy-model memory policy, diagnostics, CLI, and bounded logs. It does not own
KiroCrew sessions, provider selection, approvals, credentials, or model weights.

The harness setting belongs to KiroCrew Core, not this app. Both
`agent.acp_backend` and `agent.member_acp_backend` must be `claude` for dashboard
sessions and crew-member sessions to use the same Claude Code path.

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
qwenctl stop all
qwenctl doctor --check
qwenctl logs 80
```

`qwenctl` defaults to the app runtime directory and can be redirected with
`QWEN_WORKSPACE`.

`qwenctl stop all` waits up to 60 seconds for the unload scripts. Override that
client limit with `QWEN_STOP_TIMEOUT_SECONDS` when a larger model needs longer to
release memory. A timeout means the outcome is unknown; check `qwenctl status`
before retrying.
