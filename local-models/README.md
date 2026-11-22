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
control, Solstice retains its template-selected depth, and Nemotron uses
template thinking. The optional `high` profile forces the
model-specific high setting. LFM exposes no reasoning control, so it remains a
tool-use model rather than being mislabeled as reasoning-capable.

LM Studio is **retired** (app and data removed 2026-11-13), and legacy `LFM 2.5 2.6B`, `Nemotron 3.5 Lightning`, and `Thinklite 27B` (`:8098`) routes were retired and SHA-256 archived on 2026-11-21. Every active local chat model is now served by oMLX (`:8095`) or the dedicated llama.cpp Qwen3.8 server (`:8096`).

## Runtime locations

- App source: the installed `local-models` app directory.
- App runtime: `${KIROCREW_HOME:-$HOME/.kiro/crew}/apps/local-models/data/runtime`.
- Shared models: the existing `$HOME/models` tree.
- Supervisor: `127.0.0.1:8199`.
- Active model servers: loopback ports 8095 and 8096.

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
qwenctl ensure occamy
qwenctl ensure tiel
qwenctl ensure inkling
qwenctl unload solstice
qwenctl ensure solstice-q6
qwenctl ensure qwen38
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
The shared oMLX process serves **Flint**, **Solstice Q6**, **Occamy oQ6e MTP**, **Tiel-Coder oQ6e MTP**, and
**Inkling 2 Mini oQ4e MTP** (plus **GLM-OCR**) on `:8095`. It keeps up to
two compatible routes resident, subject to a 72 GB default weight budget, so
two chats can use different models without one evicting the other. A third
route unloads only the idle least-recently-used weight. An in-flight request is
never killed. If active routes temporarily consume the remaining budget, the
new request enters a bounded capacity queue and loads after one finishes. Status
shows resident route/byte use, free capacity, active leases, and queued
admissions; impossible routes return an explicit capacity error.

The Qwen3.8 Flash Next V3.1 route is a dedicated llama.cpp server on loopback
port 8096. It serves the pinned `unsloth/Qwen3.8-Flash-Next-GGUF`
UD-Q3_K_XL checkpoint plus the shared Q8 MTP head and F16 vision projector,
using the Unsloth-patched runtime at
`$HOME/Models/runtimes/qwen38-v31-unsloth-llama.cpp`. The route uses an explicit
131,072-token context (no `--fit`), one inference slot, MTP depth 1, and
`--load-mode mlock` so the 87 GB checkpoint stays resident instead of paging
(without mlock decode measured ~22 tok/s; with it ~49-51 tok/s). It replaced the
stale LM Studio `q3_k_xl` route while
using `claude-qwen3.8-flash-next-local` as the KiroCrew-facing selector.
The legacy `[1m]`-suffixed id (`claude-qwen3.8-flash-next-local[1m]`) and bare id remain accepted for direct compatibility. A cold
load is bounded at 15 minutes because macOS can spend several minutes mapping
the 87 GB model under memory pressure; ACP model switches should use a warm
route rather than treating that cold mapping as a selector failure.

Both the Qwen3.8 V3.1 route and the shared oMLX owner are exclusive. The
supervisor refuses a competing cold load while that owner has an active
request. Otherwise it stops every other local-model owner or route before
starting the exclusive route. An ordinary model similarly releases an idle
exclusive owner first. This policy is enforced by the supervisor rather than
documented as an operator convention.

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

The legacy Thinklite route (`:8098`, `$HOME/Models/llm/thinklite-27b-mlx-4bit`)
was **retired and SHA-256 archived on 2026-11-21** to `/Volumes/external/Research_AI_Archives/models/`,
alongside `nemotron-3.5-lightning` and `Qwen3.5-9B-MLX-4bit` (`38.33 GB` SSD
reclaimed); `Inkling 2 Mini` (`oQ4e-mtp`) replaced it on the shared `:8095` oMLX
server with higher coding benchmarks and faster decode.

The shared oMLX owner defaults to a one-hour idle TTL so a short pause does not
discard its warm model memory and prompt cache. Override it with
`QWEN_IDLE_TTL_OMLX_SECONDS`; `0` pins the owner until an explicit unload. The
Local Models page can change the shared-oMLX, Thinklite, and Qwen3.8 intervals
live; saved values are written to `idle_ttl.json` in the app runtime and
survive service restarts. `qwenctl stop all` waits up to 360 seconds because Metal
teardown can be slow; override with `QWEN_STOP_TIMEOUT_SECONDS`.

## Prototype model: proto-nemotron-rsi (REMOVED 2026-11-13)

The research checkpoint `proto_nemotron_rsi_champion` was **deleted from the internal
disk on 2026-11-13** (17 GB reclaimed) together with `base-nemotron-lightning-ref`
(17 GB). Both were unrouted orphans: no supervisor route, no router alias, no
`models.yaml` entry. Byte-identical copies remain on the external archive:

- `/Volumes/external/Research_AI_Archives/checkpoints/proto_nemotron_rsi_champion`
- `/Volumes/external/Research_AI_Archives/checkpoints/base_nemotron_3.5_lightning`

To serve the prototype again, copy one back to `~/Models/omlx/<name>`, re-register it
in `~/.omlx/model_settings.json`, then add the route. Historical A/B note: measured
against the served Lightning on 7 small tasks both scored 7/7; no measurable
improvement, and the model card's larger claims were not reproducible with this
harness.

## Served Local Models — Capabilities, Measured Speeds & Limitations (Audited 2026-11-21)

Live measurements below were recorded sequentially (one loaded route at a time) on
**Apple M4 Max 128 GB** running supervisor `:8199` (v12) over `oMLX` (`0.8.0rc1` baseline; `0.8.2` `--with-custom-kernel` verified for `tiel-coder-35b-a3b-oq6e-mtp`, `inkling-2-mini-oq4e-mtp`, & `occamy-1.0-oq6e-mtp`).

| Route (`:8199`) | Architecture & Active Params | Disk / RSS | Ctx (`oMLX` / Cfg) | Measured Decode | Strengths & Verified Role | Hard Limitations |
| --- | --- | --- | --- | --- | --- | --- |
| `tiel-coder-35b-a3b-oq6e-mtp` (`tiel`, `tiel-coder`, router `claude-local-tiel-coder`) | `Qwen3.5-MoE` (`peculiar-ragdoll/Tiel-Coder-35B-A3B-MLX-oQ6e-MTP` on `Ornith-1.5`) 35B / **3B active** (`256` experts, `8+1`) + Sharp template + vision + trained MTP | `28G` (`30.4 GB`) / `12.47 GB` | `262,144` / `65,536` out | **`164.98–177.73 tok/s`** w/ `mtp_enabled: true` vs `104.59–110.68 tok/s` MTP OFF (`1.606x` speedup); `149.51` tool call; `134.13` vision; `0.62s` `:8787` | Fast coding + vision MoE (`temp=0.6`, `top_p=0.95`, `top_k=20`, `thinking_budget_tokens=8192`); card GGUF: `12/25` SWE-bench-Live, `Claw-Eval 67.2`. | Poor general trivia (`MMLU-Pro 73.7` 4-bit); fewer clarifying questions (`-5.1` pts vs base); EN/ZH only; card scores measured on GGUF; never run `-MTP` MLX build in LM Studio. |
| `occamy-1.0-oq6e-mtp` (`occamy`, `fast`) | `Qwen3.5-MoE` 35B / **3B active** (`256` experts, `8+1`) + merged MTP | `28 GB` / `12.35–12.75 GB` | `262,144` (SFT `131k`) / `65,536` out | **`174.72 tok/s`** (`oMLX 0.8.2`, `max_tokens=8192` JSON); `146.9`–`161.1 tok/s` (`0.8.0rc1`) | Fast default co-work & tool-calling executor (`Terminal-Bench 2.1: 59.0%`, `Claw-Eval: 82.2%`); docs, tests, isolated bug fixes, `redteam --effort high`. | 3B active ceiling; truncated inside `<think>` when `max_tokens <= 2048` on `0.8.2` (use `>= 8192`); NOT trained for native desktop/browser GUI clicking (vision tower frozen during SFT, visual MTP OFF); require explicit formatting contracts for raw diffs. |
| `inkling-2-mini-oq4e-mtp` (`inkling`, `inkling-2-mini`, router `claude-local-inkling`) | `Inkling` Looped MoE+VLM 26.4B / **3.4B unique (5.4B compute-effective via 3x loop)** + `0.318B` DSpark MTP | `16G` / `16.32 GB` | `1,048,576` (`1M` native) / `65,536` out | **`47.64 tok/s`** JSON fix; **`55.0 tok/s`** tool call; **`53.83 tok/s`** vision; **`57.6`–`67.3 tok/s`** CLI efforts | Highest-accuracy compact coding + native vision local specialist (`DeepSWE v1.1: 48.2%`, `SWEBench Pro v2 Hard: 77.9%`, `SWEBench Verified: 79.2%`, `Vibe Code Bench v1.1: 77.9%`, `Terminal Bench v2.1: 71.6%`, `ScreenSpot Pro: 76.5/87.7%`). | ~`2.6x`–`3.7x` slower decode than Occamy (`3x` looped layers); Thinking Machines model card warns of **repetitive debug loops** and **destructive/imprecise tool-call edits without strict caps** -> keep strict `max_tokens`/`max_steps` caps + Gemini Web spec / Occamy red-team. |
| `flint-oq6e` (`flint`) | `FlintForCausalLM` (`RecursiveSI/flint`) 39.8B / **~2.5B active** (`256` experts, `6+1`) | `31 GB` / `11.96 GB` | `262,144` | **`100.4 tok/s`** JSON fix; `83.68 tok/s` tool call | Dedicated coding-agent sibling (`SWE-bench Pro v2: 89.7%`, `SWE-bench Verified: 74.2%`, `Terminal-Bench 2.1: 54.9%`); valid OpenAI tool calling. | **Text-only** (no vision input despite generic `vlm` metadata); `dflash_enabled` now pinned `false` (`thinking_budget_tokens=4096`), eliminating missing-draft warnings. |
| `solstice-27b-oQ6e` (`solstice`, `solstice-q6`, `claude-local-solstice-q6`) | `Qwen3.5` **Dense 27B** (`DavidAU/Qwen3.8-27B-TURBO-Fable-Cold-Fusion` Heretic Uncensored merge) | `22 GB` / `22.80 GB` | `250,000` (pinned cap; `1M` YaRN cfg) / `32,768` out | **`28.77 tok/s`** JSON fix | Retained uncensored 27B dense model + `698`-tok default prompt template (`max_tokens=32768`, `thinking_budget_tokens=8192`, `:8787` smoke PASS). | **~6x slower than Occamy (`0.8.2`)** due to dense memory-bandwidth reads and higher RAM (`22.8 GB`). Reserve for uncensored / dense runs rather than fast interactive loops. |
| `qwen3.8-flash-next-v31-mtp` | `Qwen3.8-Flash-Next` (`125B` / `6B` active + `51B` n-gram + `4B` MTP) `UD-Q3_K_XL` + Q8 MTP + F16 `mmproj` | `87 GiB` (`mlock` `:8096`) | `131,072` (server cap) | `~49–51 tok/s` w/ `mlock` (historical) | Strongest heavy local multimodal SWE model (`DeepSWE 1.1: 58.7%`, `SWE-bench Pro: 62.5%`, `ClawEval-MM: 64.4% pass@3`). | Exclusive single-owner allocation (stops all `:8095` oMLX routes); cold load takes minutes; warm-load before ACP switches. |
| `glm-ocr-mlx-8bit` | `GlmOcr` `0.9B` 8-bit (`:8097` / `:8095`) | `1.5 GB` | `131,072` / `16,384` out | Fast 0.9B VLM | OCR & document parsing (`temperature=0.0`, `enable_thinking=false`). | Strictly OCR/extraction; not a reasoning or coding model. |

### Portfolio Consolidation & Runtime Hygiene (`2026-11-21`)

- **Archived to `/Volumes/external/Research_AI_Archives/` (`125` files SHA-256 verified, `0` mismatches) & removed locally (`38.33 GB` SSD reclaimed, `209.68 -> 248.01 GB` free):** `nemotron-3.5-lightning-mlx4bit-mtp` (`17G`) + `nemotron-3.5-lightning-mtp` (`568K`), `thinklite-27b-mlx-4bit` (`15G`) + `thinklite-27b-mtp-4bit` (`247M`) (`:8098` retired), and unrouted `Qwen3.5-9B-MLX-4bit` (`5.6G`).
- **Consolidated routes & configs:** Unlinked duplicate/retired symlinks (`nemotron-3.5-lightning-30b-a3b-mtp`, `qwen3.6-35b-a3b-oq4e-mtp`, `solstice-27b-oQ4e`), removed dead `lfm2.5-2.6b`, upgraded `~/.omlx/model_settings.json` to **`version: 2`** with `6` oMLX models (`0` version/DFlash/Tiel-MTP warnings in `omlx.log`), router (`10` advertised routes incl. `claude-local-tiel-coder`), and confirmed `stack-doctor.sh --check` **`RESULT: healthy`**.
- **HF / Unsloth notes:** Both **`Inkling 2 Mini`** (`mlx-community/Inkling-2-Mini-oQ4e-mtp`) and **`Tiel-Coder-35B-A3B`** (`peculiar-ragdoll/Tiel-Coder-35B-A3B-MLX-oQ6e-MTP`, `mtp_enabled: true` locked after `1.606x` A/B win) are installed & verified live on `oMLX 0.8.2`. `Nemotron-3.5-Bolt-E4B` (`4–6 GB`, text-only) awaits an MLX build.
