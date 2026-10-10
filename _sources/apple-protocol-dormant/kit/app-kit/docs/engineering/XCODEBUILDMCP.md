# XcodeBuildMCP integration decision

**Recommendation: include as optional Mac-side development tooling, not an app dependency.** Reviewed on 2026-09-06. Pin `2.7.0` at commit `c79f4eb9b7b96680d5a774acb0ae525416d254fb`; the latest-release endpoint returned that version in this research. It has not been installed or runtime-tested on the owner's Mac.

## Why it helps
The upstream CLI/MCP exposes native project/build/test and simulator workflows, with optional UI, log and debugging capabilities. This can give a coding agent a concrete build/run/observe feedback loop instead of relying only on code generation. Actual tool names and parameters must be discovered from the installed version; examples are not a substitute for current schemas.

Apple does not require XcodeBuildMCP to publish. `xcodebuild`, `simctl`, Xcode and real-device tests remain valid routes. Apple's Xcode agent/`mcpbridge` integration is a separate option; choose the smallest useful tool surface rather than enabling duplicate bridges blindly.

## Reviewed defaults
- Exact version is recorded in [toolchain-lock](../../config/toolchain-lock.json). No `@latest` runs automatically.
- Project profile: [.xcodebuildmcp/config.yaml](../../.xcodebuildmcp/config.yaml), `schemaVersion: 1`, `sentryDisabled: true`, `enabledWorkflows: [simulator]`.
- Wrapper also sets `XCODEBUILDMCP_SENTRY_DISABLED=true` and an explicit `XCODEBUILDMCP_CWD`. Configuration precedence and session defaults can change effective settings: inspect them in the running client.
- Upstream says `enabledWorkflows` limits MCP exposure, **not CLI access**. It is not an authorization sandbox. Simulator workflows can still modify simulator state; inspect the tool list and maintain actual client permissions.
- Do not set a fake scheme, guessed simulator or stale project path in shared config. Set verified session defaults per worktree and inspect before using state-changing tools.
- Upstream documents internal error telemetry and an opt-out. Disabling it does not disable the coding client's own provider uploads or make customer data safe to send.

## Important supply-chain caveat
The upstream README states that it requests `xcodebuild` to skip macro validation. This kit does **not** treat that bypass as safe by default. Review macros, plugins and build phases before executing them and retain G084: an independent native build without unreviewed validation bypasses. Do not add global Xcode trust/validation-disabling defaults to make an agent happy.

## Installation, deliberately not automated
After owner approval, select a published binary/package from the upstream release. Verify version, architecture, license, checksum and runtime compatibility. The reviewed arm64 artifact hash is in the lock. Use a maintained runtime when choosing npm; the upstream's minimum Node/Xcode version is not advice to use an obsolete runtime or Apple's submission SDK minimum. Homebrew installation and upgrades are mutable unless the resulting version is deliberately checked.

No binary, npm cache, credential, model weight or vendor source tree is bundled. Package installation can execute untrusted code; review first. The wrapper expects a reviewed `xcodebuildmcp` executable already installed and rejects another version.

## Connect a client
Read [client examples](../../config/mcp/README.md). These are opt-in templates, not active global configuration. Set absolute paths; preserve existing MCP servers. Start the server from the target **repository**, including when the kit is attached under `.apple-kit`. In attached mode copy/review the optional project profile at the actual repo root only if no conflicting profile exists.

`bash /ABS/KIT/scripts/mcp_server.sh /ABS/REPO` sets cwd and telemetry opt-out, drops inherited `XCODEBUILDMCP_*` settings and starts MCP stdio only after `scripts/mcp_pin.py check` passes: the bounded `--version` names the locked version, the resolved executable matches `installed_binary_sha256`, and the repository's `.xcodebuildmcp/config.yaml` equals the reviewed profile (`project_config_sha256`). The binary hash is `null` until the owner records it: run `bash /ABS/KIT/scripts/mcp_server.sh --show-pins /ABS/REPO`, review the printed executable and hash, and record it in the lock. Until then the wrapper refuses to start. The client must give it code-execution authority knowingly. Review the tool list before enabling UI automation, physical-device operations, native-IDE bridge or project creation.

## Native Xcode alternative
With a compatible released Xcode and its agent features configured, `xcrun mcpbridge` can expose Apple's native Xcode integration. The upstream `xcode-ide` bridge requires Xcode 26.3+; actual availability/trust prompts depend on the installed Xcode. Do not start both an independent native bridge and a duplicate upstream bridge by default. Neither replaces device signing, owner consent or Apple's review.

## Skills and validation
Upstream offers optional MCP/CLI skills through its initialization workflow. Our `.agents/skills/xcodebuildmcp` already steers this kit. Review vendor skill imports in a separate scope; never overwrite root instructions blindly. G090 requires proving the actual client discovers the expected skill and tools.

Run: version/help → configuration inspection → project discovery → isolated simulator build/test → inspect logs/screenshots → independent native validation. Record failures rather than pretending Linux can run Xcode. Separate worktrees, daemon defaults, DerivedData and simulator ownership for concurrent agents.

## Primary sources and update checks
Use T02–T10 in [source registry](../../research/SOURCES.md): pinned upstream README, releases, configuration, privacy, clients, workflows, CLI, skills and Xcode IDE bridge. Source URLs and reviewed dates are also embedded in the relevant skill. Follow [dependency updates](../../workflows/13_DEPENDENCY_UPDATES.md) before changing the pin.
