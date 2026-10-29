# Claude-only KiroCrew harness migration

Date: 2026-10-29

## Outcome

KiroCrew uses Claude Code for both ordinary dashboard sessions and crew-member
sessions. OpenCode is removed from the installed toolchain and its private
configuration, state, and data are quarantined for recovery without reading the
conversation contents.

This change does not merge KiroCrew Core into `kirocrew_apps`. Core continues to
own sessions, agents, provider routing, approvals, and execution receipts. The
repository change is limited to the Local Models app metadata and runtime
documentation plus this migration record.

## Root cause

The 3 h 47 m Solstice turn did not spend its time in shell work. Its runtime
telemetry recorded 31 model calls, about 2,543,137 cumulative input tokens,
about 82K prompt tokens per call, 2,768 output tokens, no cache reads, and only
8.5 seconds across 30 Bash calls. The selected KiroCrew agent was
`kirocrew-conductor`; the harness was OpenCode and its internal mode was
`build`.

The final long turn was therefore not using the AWS conductor. Earlier metadata
in the same conversation names `aws-operations-conductor`, but the agent changed
at 11:18:41 local, before the 3 h 47 m turn. The sensitive transcript was not
opened to reconstruct any more than that.

That combination repeatedly resent a large context through a harness/mode that
provided no cache reuse. Long elapsed time therefore came from model-turn and
context overhead, not from the commands themselves. A controlled comparison
from the same investigation recorded:

| Harness | Solstice input tokens | Elapsed |
| --- | ---: | ---: |
| OpenCode | 69,478 | 354.8 s |
| Claude Code | 15,521 | 71.5 s |

This is evidence for the observed request class, not a universal benchmark.

The sensitive conversation was not opened or quoted. The diagnosis used only
the metadata and bounded telemetry described above.

## Before and after

| Setting | Before | After |
| --- | --- | --- |
| `agent.acp_backend` | `claude` | `claude` |
| `agent.member_acp_backend` | `opencode` | `claude` |
| `agent.default_agent` | empty, resolving to the aggregate default template | `kirocrew-team-lead` |
| `agent.model` | OpenCode-qualified Lightning ID | `claude-local-nemotron-lightning[1m]` |
| OpenCode package | `opencode-ai` 1.19.4 installed | uninstalled |

The live Gateway was started before these values were normalized. Configuration
alone is not runtime acceptance; the Gateway must be restarted and bounded
sessions must complete on the resulting process.

## Agent hierarchy

KiroCrew already ships the required separation, so this migration does not add a
new lean agent:

- `kirocrew-team-lead` is the normal entry point. It handles small work and
  dispatches larger work items.
- `kirocrew-conductor` owns long-horizon goals and dispatches work. It never
  performs the work itself.
- `kirocrew-worker` executes one dispatched item with the full worker toolset and
  reports structured status.
- App conductors such as `aws-operations-conductor`,
  `local-models-conductor`, and the Learning Hub tutors retain app-scoped tools
  and resources.

Folder defaults and explicit agent selection continue to route specialist work
to specialist agents. A plain new session uses the team lead rather than the
aggregate default surface.

## Local-model policy repair

The first all-model speed pass found a separate Local Models race. A competing
heavy-model request could evict a heavy model that still held an active request
lease. That killed the in-flight request, discarded its load time, and allowed
two clients to alternate Bolt and Qwen Flash-Next until they timed out.

Local Models `0.1.4` now refuses the competing heavy route with an explicit
policy conflict while the resident heavy model has an active request:

```text
active heavy model nemotron-3.5-bolt-74b-a9b has 1 request(s)
```

The browser page still shows the bounded result; callers should inspect
`Local Models` status rather than treating the immediate conflict as a load
failure. The supervisor remains on-demand. At the cleanup checkpoint all three
model servers were stopped; a preserved dashboard session may subsequently load
its owner server again, and the normal 600-second idle TTL applies after its last
request.

`qwenctl stop all` also now uses a 60-second client timeout. The previous
20-second limit expired just before an otherwise successful unload completed and
misfired as "supervisor not running".

## Observed local-model speed

These one-turn checks ran through the actual Claude Code router with tools
disabled and the prompt `Reply with exactly ... and nothing else.` They measure
the current machine and configuration, not a general model quality score.

| Route | State | Wall time | Observed result |
| --- | --- | ---: | --- |
| Nemotron Lightning | resident | 0.98 s | 5 output tokens |
| Solstice 27B Q4 | resident | 2.56 s | 4 output tokens |
| Ternary Bonsai 2 27B | resident | 2.01 s | 40 output tokens |
| Nemotron Bolt 74B | resident | 9.50 s | 5 output tokens |
| Qwen Flash-Next | cold heavy load | 76.38 s | 34 output tokens |

The Qwen cold run included about 56 seconds of model loading and about 19 seconds
of prompt processing; that separation comes from its llama.cpp timing log. A
later Qwen retry was cancelled because another dashboard session held a local
model lease, which is the contention path the new policy now refuses cleanly.

## OpenCode removal and recovery

OpenCode is npm-managed, not Homebrew-managed. Removal uses
`npm uninstall -g opencode-ai`; it must not be represented as a Homebrew
uninstall.

The following user paths are moved into a timestamped quarantine directory under
the user's Trash without opening their contents:

- `~/.config/opencode`
- `~/.local/share/opencode`
- `~/.local/state/opencode`
- `~/.cache/opencode`

This run moved them to:

```text
~/.Trash/kirocrew-opencode-quarantine-20261029T154431Z
```

The quarantine measured 178,748 KiB: 63,104 KiB configuration, 109,836 KiB data,
5,808 KiB cache, and an empty state directory. The npm package and `opencode`
executable were removed from `/opt/homebrew`; this was not a Homebrew uninstall.

The quarantine is recoverable by moving those four exact directories back after
reinstalling the package. No transcript is inspected as part of recovery or
verification.

## Verification

Acceptance requires all of the following on the restarted Gateway:

1. Both config fields read back as `claude`.
2. The default template resolves to `kirocrew-team-lead`.
3. A bounded Claude Code sentinel completes.
4. A bounded explicit `kirocrew-conductor` session completes.
5. A bounded `local-models-conductor` session completes.
6. No OpenCode process remains.
7. `opencode-ai` and the `opencode` executable are absent.
8. Local Models tests, cross-app tests, and portability tests pass.

Configuration, registration, installation, runtime execution, and cleanup are
reported separately. None substitutes for another.

Observed on 2026-10-29:

- Team lead, explicit `kirocrew-conductor`, `local-models-conductor`, and
  `aws-operations-conductor` canaries all completed on `claude-agent-acp`.
- A default no-agent canary selected
  `claude-local-nemotron-lightning[1m]` and completed on Claude Code.
- `kirocrew policy explain agent_backend opencode` reports `DENIED` by the
  `rule1-deny` policy rule; the running Gateway was restarted after that policy
  was installed.
- The live heavy-policy conflict canary returned the new explicit active-lease
  refusal without stopping Bolt.
- Local Models `0.1.4` is installed, enabled, and its backend health returns
  `{"ok":true,"app":"local-models"}`.
- The installed supervisor and source supervisor have the same SHA-256, and the
  LaunchAgent runs the installed path.
- At the verified cleanup checkpoint, all three local model servers reported
  `down` with zero active requests. A later final-state readback showed one
  preserved dashboard session had reloaded Lightning's shared Bolt owner. The
  other two servers remained down and the live Bolt lease was left untouched.
- `opencode-ai` is absent from the global npm list and no `opencode` process or
  executable remains.
- Local Models tests passed 11/11, root cross-app and portability tests passed
  58 with 7 subtests, UI tests passed 3/3, and UI typecheck/build and shell syntax
  checks passed.

## Final system audit

The final readiness pass checked the installed application, harness, local model
providers, package versions, and generated caches separately:

| Component | State at audit |
| --- | --- |
| KiroCrew desktop | Installed `0.12.0`; stable feed advertises `0.10.0`, so there is no newer feed release to install |
| KiroCrew app packages | All 10 source manifests and installed versions match; Local Models is `0.1.4` |
| Claude Code | Updated `2.1.311` -> `2.1.312`; ACP bridge present |
| LM Studio | `0.4.26+4`, matching the current Homebrew cask version; not brew-managed and not running |
| oMLX | `0.7.2`; all four custom kernel groups import, and the Bolt DFlash patch is applied |
| MTPLX | `2.12.2`, matching the current PyPI release; MLX `0.32.2`, MLX-LM `0.31.3` |
| llama.cpp | Local Unsloth `0.5.0-dev`, build `11160`, commit `a3c12db9d`; no Git metadata is present for a safe in-place update |
| OpenCode | Package and executable absent; backend denied by policy |

The oMLX tap advertises `0.7.3rc1`. Its custom-kernel build was attempted after
installing Apple's missing Metal Toolchain, but the upstream formula failed its
own final check with `ModuleNotFoundError: No module named 'spacy'`. Homebrew
removed the partial keg and restored the last-known-good `0.7.2`. A bounded
Lightning request then completed through the installed 0.7.2 stack in 0.50
seconds with the custom kernel and DFlash patch intact. The tap release remains
the only known update blocker.

The Homebrew update/cleanup pass upgraded Python 3.11, OpenSSL 4, and z3 and
reclaimed 401.1 MB of old Homebrew files. Local Models build/test caches totaling
138,440 KiB were moved to
`~/.Trash/kirocrew-local-models-build-cache-20261029T162155Z`.

The final app-layout audit reports 10 apps, zero duplicated agent names, 75
differing cross-app skill-name copies that predate this change, two Learning Hub
candidate snapshots totaling 43.4 MB, and only 175 KiB of unrelated regenerable
Personal Crew caches. No unrelated app-library drift was changed. The KiroCrew
storage report remains unavailable because its configured canonical source
checkout, `/Users/luisbrel/Desktop/Coding-Repositories/KiroCrew-custom`, is
absent; this repository was not recreated merely to satisfy the report.

## Rollback

To restore the previous harness choices:

```bash
kirocrew config set agent.acp_backend claude
kirocrew config set agent.member_acp_backend opencode
kirocrew config set agent.default_agent ''
npm install -g opencode-ai@1.19.4
```

If runtime OpenCode data is needed, restore the four directories from the
timestamped Trash quarantine with `mv`, then restart KiroCrew. Rollback is only
complete after the Gateway process, backend readback, and a bounded session all
agree.
