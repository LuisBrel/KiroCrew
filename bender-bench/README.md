# Bender-Bench KiroCrew App (`bender-bench`)

Installable KiroCrew App for monitoring and operating the bundled **Bender-Bench** engine (`engine/`) — Weight-Space Programming, 4-Cohort Parallel RSI Swarm, 15-Suite MLX Benchmarks, and live Neural Surgery Worker (`http://127.0.0.1:8437`) — locally or remotely through a KiroCrew tunnel.

## Architecture
- **Gateway Backend (`backend/server.py`, Python 3.12 stdlib)**: Runs inside KiroCrew Core, verifies signed principals, reads disk-backed scorecards/logs/reports/papers directly from `engine/`, and bridges live MLX compute to the worker.
- **MLX Worker (`engine/src/bender_bench/web/server.py`, Python 3.13 `mtplx` venv)**: Loopback daemon on `127.0.0.1:8437` for live tensor slicing and surgical kernels.
- **Configuration (`data/config.json`)**: Optional machine-local override copied from `data/config.example.json` (`engine_root`, `mlx_python`, `base_model_path`, `worker_port`).

## Features
- **Live 4-Cohort Swarm Telemetry**: Generation counter, sample batch progress, cumulative pipeline metrics (`tokens_processed`, `tok/s`), and Apple Silicon hardware/power telemetry (`unknown` when host telemetry is unavailable).
- **Project Switcher**: Switch between research campaigns (including **Proto** and **Jimmy**).
- **Physical MLX Surgical Kernel Simulator**: Execute Cohort 1 (`pure_svd`), Cohort 2 (`pure_dual`), Cohort 3 (`pure_graft`), and Cohort 4 (`hybrid`) weight kernels via bit-exact BF16 single-tensor slicing from `safetensors`.
- **Benchmarks, Consolidated Vault & Storage**: Filter 75+ evaluation runs, browse consolidated research notes and scorecards (`engine/docs/research_notes/`), and inspect/prune build artifacts.

## Installation in KiroCrew
```bash
kiro-crew apps install ./bender-bench --dev
kiro-crew apps enable bender-bench
kiro-crew apps doctor bender-bench
```
