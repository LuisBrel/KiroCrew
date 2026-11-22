---
name: local-models
description: Explain and operate the Local Models app's private Qwen supervisor, alias set, load/unload lifecycle, idle policy, loopback proxy, diagnostics, and logs.
---

# Local Models

Use the Local Models page at `/apps/local-models` for current state and controls.
The page is a view over app-owned supervisor APIs; it is not proof that a model
turn has completed.

## Runtime contract

- Supervisor: `127.0.0.1:8199`
- OpenAI-compatible provider surface: `http://127.0.0.1:8199/v1`
- Advertised routes include Solstice Q6 (`qwen3.8-27b-solstice-oq6e`),
  Occamy 1.0 35B A3B oQ6e MTP, Tiel-Coder 35B A3B oQ6e MTP, Inkling 2 Mini 26B A5.4B oQ4e MTP, and GLM-OCR 0.9B MLX 8-bit (`flint`, `qwen3.8-flash-next`, `lightning`, `thinklite-27b`,
  `qwen3.6`, `solstice-oq4e`, and `lfm2.5-2.6b` are retired from the advertised picker).
- Solstice Q6, Occamy, Tiel-Coder, and Inkling 2 Mini share the oMLX server on
  port 8095, with route-level loaded/unloaded residency and up to three
  compatible routes resident within the 100 GB memory budget.
- Qwen3.8 Flash Next V3.1 runs in its own patched llama.cpp process on port
  8096 with a 131,072-token context, one slot, MTP depth 1, vision, and exclusive memory.
- Warm-load Qwen3.8 before an ACP model switch. Its bounded cold-load window is
  15 minutes; the Claude Code model-switch request itself has a 10-second limit.
- The oMLX owner and Qwen3.8 V3.1 are exclusive; do not assume aliases are
  separately resident.
- Load is complete only when the requested route reports `loaded: true`.
- Unload model frees one route; stop all servers stops owner processes.
- Lifecycle actions are serialized; do not retry a slow stop as if it failed.
- Idle reaping applies according to the supervisor's per-model TTL policy.
- Process stop can outlive one HTTP request because Metal teardown is slow.

## Safe operation

1. Refresh the page and read the exact supervisor state.
2. Load only the model the owner asked for, then wait for `ready`. Loading a
   second different ordinary route is supported while both fit the shared
   oMLX budget. Exclusive routes stop idle owners first and refuse an active
   resident; let the active turn finish rather than cancelling it.
3. Unload the route, or stop all owner servers when the owner asks to release memory.
4. Use the doctor panel for a fault summary; use bounded logs only when a check
   fails.
5. Keep weights, model engines, and shared caches outside app storage.

Do not edit `~/.omlx/model_settings.json`, patch Homebrew packages, stop unrelated
processes, or change KiroCrew provider configuration unless the owner explicitly
asks for that separate maintenance action.

Qwen3.8 Flash Next V3.1 is a managed, approximately 82 GiB llama.cpp route. It
must run alone. The supervisor refuses to interrupt an active owner, stops idle
owners before loading it, and makes ordinary routes release it first.

## Served model capabilities & known limitations

- **`occamy-1.0-oq6e-mtp` (router `occamy`, 35B / 3B active MoE, `147–175 tok/s`, `262,144` ctx / `65,536` max out):** Strongest fast co-work/tool-calling default (`174.7 tok/s` at `max_tokens=8192` on `oMLX 0.8.2`; `Terminal-Bench 2.1: 59.0%`), best used for docs, tests, bounded fixes, and audits. Always set `max_tokens >= 8192` when thinking is enabled; its vision tower was frozen during SFT (visual MTP stays OFF; not a native desktop/GUI-clicking agent), complex debugging needs `--effort high`, and raw diffs need explicit formatting contracts.
- **`tiel-coder-35b-a3b-oq6e-mtp` (router `tiel`, `35B / 3B active MoE + MTP + vision`, `165.0–177.7 tok/s`, `12.47 GB` RSS, `262,144` ctx / `65,536` max out):** Installed `peculiar-ragdoll/Tiel-Coder-35B-A3B-MLX-oQ6e-MTP` (`Ornith-1.5` base + Sharp template + trained MTP). Locking `mtp_enabled: true` (`mtp_adaptive_max_depth: 3`) delivered a `1.606x` decode speedup (`177.73` vs `110.68 tok/s` MTP OFF) on `oMLX 0.8.2` (`temp=0.6`, `top_p=0.95`, `top_k=20`, `thinking_budget_tokens=8192`). Caveats: weak general trivia (`MMLU-Pro 73.7` at 4-bit), fewer clarifying questions, EN/ZH only, card plates measured on GGUF; never run `-MTP` MLX in LM Studio.
- **`inkling-2-mini-oq4e-mtp` (router `inkling[1m]`, 26.4B / 3.4B unique / 5.4B compute-effective looped MoE+VLM, `47.6–67.3 tok/s`, `16.3 GB` RSS, `1,048,576` (`1M`) native ctx / `65,536` max out):** Highest-quality compact coding + native vision local specialist (`DeepSWE v1.1: 48.2%`, `SWEBench Pro v2 Hard: 77.9%`, `SWEBench Verified: 79.2%`, `Vibe Code Bench v1.1: 77.9%`, `Terminal Bench v2.1: 71.6%`, `ScreenSpot Pro: 76.5/87.7%`). ~2.6x–3.7x slower than Occamy (`3x` looped layers); enforce strict `max_tokens`/`max_steps` caps + spec/red-team gates due to card warnings on repetitive debug loops and imprecise tool calls.
- **`flint-oq6e` (39.8B / ~2.5B active MoE, ~`100 tok/s`, `262k` ctx — retired from advertised picker 2026-11-22):** Text-only coding-agent sibling (`SWE-bench Verified: 74.2%`, `SWE-bench Pro v2: 89.7%`), `dflash_enabled=false` cleanly set in `model_settings.json` (`version: 2`).
- **`solstice-27b-oQ6e` (router `solstice`, Dense 27B, ~`29 tok/s`, `250,000` pinned ctx / `32,768` max out / `22.8 GB` RSS):** Retained uncensored 27B dense merge (`thinking_budget_tokens=8192`).
- **`qwen3.8-flash-next-v31-mtp` (`87 GiB`, `131k` ctx, `:8096` — retired from advertised picker 2026-11-22):** Exclusive heavyweight multimodal coding route (`58.7%` DeepSWE 1.1; stops `:8095`).
- **`glm-ocr-mlx-8bit` (router `glm-ocr`, `1.5 GB`, `131,072` native ctx / `16,384` max out, `enable_thinking=false`):** Strictly 0.9B OCR extraction (`temperature=0.0`).
- **Retired & archived (`2026-11-21`):** `nemotron-3.5-lightning`, `thinklite-27b` (`:8098`), `Qwen3.5-9B`, dead `lfm2.5-2.6b`, and duplicate `qwen3.6`/`solstice-oq4e` symlinks (`38.33 GB` reclaimed; SHA-256 archived externally).

