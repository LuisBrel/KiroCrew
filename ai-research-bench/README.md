# AI Research Bench KiroCrew App (`ai-research-bench`)

Installable KiroCrew App for monitoring and operating the unified **AI Research Bench** engine (`$AI_RESEARCH_BENCH_ROOT` via `data/config.json` or bundled `./engine`) — Weight-Space Programming, 4-Cohort Parallel RSI Swarm, 15-Suite MLX Benchmarks, and live Neural Surgery Worker (`http://127.0.0.1:8437`) — locally or remotely through a KiroCrew tunnel.

## Architecture
- **Plane 1 — Gateway Backend (`backend/server.py`, Python 3.12 stdlib)**: Runs inside KiroCrew Core, verifies signed principals (`X-KiroCrew-Proxy`), reads disk-backed scorecards/logs/reports/papers directly from `engine/`, and bridges live MLX compute to the worker.
- **Plane 2 — MLX Worker (`engine/src/ai_research_bench/web/server.py`, Python 3.13 `mtplx` venv)**: Loopback daemon on `127.0.0.1:8437` for live BF16 safetensors slicing, SVD/Procrustes/Sinkhorn/Hybrid surgical kernels, and ground-truth evaluation flights.
- **Configuration Precedence**: Environment variables (`BENDER_BENCH_ROOT`, `BENDER_MLX_PYTHON`, `BENDER_BASE_MODEL_PATH`, `BENDER_WORKER_HOST`, `BENDER_WORKER_PORT`) > `data/config.json` > `~/.config/bender-bench/config.json` > bundled `./engine` defaults (template in `data/config.example.json`).

## 5-Tab UI Guide
1. **Overview & Swarm**: Switch campaigns (`proto`, `jimmy`, etc.), start/stop the MLX Worker (`:8437`), launch/stop swarm loops, inspect `crowned` vs `shielded` tournament generations, and view live logs.
2. **Benchmarks & Traces**: Compare 15-suite ground-truth scorecards (`Base` vs `Champion` vs `Delta`), run verification flights (uncached suites return explicit `cache_miss`), and inspect Pelican/trace records.
3. **Weight Lab**: Inspect local model inventory (`weights_ready` vs `config_only`), pick a cohort (`pure_svd`, `pure_dual`, `pure_graft`, `hybrid`), set layer/rank/alpha presets, and run bit-exact BF16 safetensors slices on Metal (returns HTTP `422 weights_unavailable` if weights are absent).
4. **Library & Reports**: Browse consolidated research notes (`engine/docs/research_notes/`), generation scorecards, outputs, and landmark papers (`engine/papers/`).
5. **Storage & Health**: View disk footprint breakdown, run dry-run-first safe pruning (`caches`, `tmp`), and inspect resolved runtime diagnostics.

## Troubleshooting
- **Port `8437` vs `8420`**: Bender-Bench uses `127.0.0.1:8437` so it never collides with `RSI-Harkness` on `8420`.
- **`unknown` telemetry**: Shown intentionally when no live swarm status file or host power metric is present (synthetic fallbacks are disabled).
- **`422 weights_unavailable`**: Selected model has config metadata only or missing `.safetensors` shards on disk.

## Features
- **Live 4-Cohort Swarm Telemetry**: Generation counter, sample batch progress, cumulative pipeline metrics (`tokens_processed`, `tok/s`), and Apple Silicon hardware/power telemetry (`unknown` when host telemetry is unavailable).
- **Project Switcher**: Switch between research campaigns (including **Proto** and **Jimmy**).
- **Physical MLX Surgical Kernel Simulator**: Execute Cohort 1 (`pure_svd`), Cohort 2 (`pure_dual`), Cohort 3 (`pure_graft`), and Cohort 4 (`hybrid`) weight kernels via bit-exact BF16 single-tensor slicing from `safetensors`.
- **Benchmarks, Consolidated Vault & Storage**: Filter 75+ evaluation runs, browse consolidated research notes and scorecards (`engine/docs/research_notes/`), and inspect/prune build artifacts.

## Installation in KiroCrew
```bash
kirocrew app install ./ai-research-bench --dev
kirocrew app enable ai-research-bench
```
