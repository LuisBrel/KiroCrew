# Bender-Bench Repository Architecture & Module Wiring

This reference maps every module, entry point, database schema, and API endpoint in `$BENDER_BENCH_ROOT`.

---

## 1. Directory Tree & Module Map

```
bender-bench/
├── config/
│   ├── hardware_m4max.yaml        # M4 Max 128GB memory bounds, AMX CPU stream, Metal GPU limits
│   ├── models.yaml                # Model architectures and paths (Gemma, Qwen, Nemotron, DeepSeek)
│   └── safety_zones.yaml          # Zone Red (locked), Yellow (nullspace), Green (plastic) rules
├── data/
│   ├── leaderboards/              # Cached snapshots of LMSYS Arena & OpenLLM
│   └── official_protocols.json    # Citations and official scores for 13 scientific benchmark suites
├── docs/
│   └── RESEARCH_CHRONOLOGY_AND_DAILY_LOGBOOK.md  # Authoritative day-by-day research logbook
├── checkpoints/
│   ├── jimmy_zero_regression_champion/  # 4.198 GB Crowned Physical Champion (+9.0% macro leap, 0.0% reg)
│   ├── jimmy_gen_1_gsm8k/         # Gen 1 Math Steered Checkpoint
│   └── jimmy_gen_3_ifeval/        # Gen 3 Instruction Steered Checkpoint
├── export/
│   ├── jimmy_zero_regression_hf/  # Valid Hugging Face Hub export format
│   └── gdrive_archives/           # Compressed archives for Google Drive cloud backup
├── outputs/                       # Consolidated Model Experiment Hubs
│   └── jimmy_4b_zero_regression/  # Canonical findings, papers, scorecards, and manifests
│       ├── README.md              # Master experiment index
│       ├── 01_research_paper/     # Manuscript, PDF, LaTeX, Blueprint, Abstract
│       ├── 02_findings_and_evaluations/ # Scorecard JSON, Dossiers, Milestone PDF, HTML/SVG
│       ├── 03_publishing_and_social/    # Live HF README, Social Launch Kit, Links
│       └── 04_cloud_archives_and_weights/ # Weights manifest, local pointers, quickstart
├── scripts/
│   ├── archive_to_gdrive.py       # Cloud packaging, MD5 verification, and direct upload
│   └── run_lmstudio_pelican_benchmark.py # Local OpenAI-compatible benchmark runner
├── ledger/
│   ├── flight_recorder.db         # SQLite3 database (WAL mode) storing turns, runs, tournament standings
│   ├── jimmy_status.json          # Live orchestrator heartbeat (is_running, ETA, wattage, step)
│   └── jimmy_live.log             # Persistent streaming terminal logs
├── papers/                        # 26 Cached local research PDFs
├── src/bender_bench/
│   ├── cli.py                     # 'bender' CLI entry point (scan, rsi, merge, swarm, arena, diff)
│   ├── core/
│   │   ├── model_loader.py        # Multi-architecture zero-copy MLX loader (Gemma, Qwen, Nemotron, DeepSeek)
│   │   ├── shadow_twin.py         # Copy-on-write Shadow Twin manager with instant rollback
│   │   ├── patch_manager.py       # .wsp patch creator, SHA-256 verifier, delta stacker
│   │   └── generator.py           # Native MLX autoregressive generation & thinking token loop
│   ├── cartography/               # 8-Dimensional Neural Cartography Suite (L0–L7)
│   │   ├── l0_spectral_atlas.py   # fast_svd, effective rank, power-law alpha, condition number
│   │   ├── l1_circuit_topology.py # GQA induction, OV copying, Weight-Space Logit Lens
│   │   ├── l2_dependency_graph.py # Cross-layer subspace coupling I(A -> B)
│   │   ├── l3_fragility_map.py    # Wanda activation saliency + diagonal Fisher sensitivity
│   │   ├── l4_knowledge_index.py  # Fact memory vs. procedural routing index
│   │   ├── l5_contrastive_probe.py# Contrastive causal direction vector u, top-K writer columns
│   │   ├── l6_polysemantic_demix.py# Superposition score and sparse basis demixing
│   │   └── l7_platonic_scanner.py # Davis-Kahan Theorem 2 kernel mismatch against teacher
│   ├── eval/
│   │   ├── fast_gatekeeper.py     # Anchor KL-divergence, perplexity drift, N-gram watchdog
│   │   ├── ground_truth_evaluator.py # 100% real autoregressive generation on Metal (SymPy, AST, regex)
│   │   ├── pareto_gate.py         # Multi-Objective Pareto Anchor Gate (zero-regression enforcement)
│   │   └── strict_pipeline.py     # Two-Trial Diff Verification Gate (rescues vs regressions)
│   ├── surgery/
│   │   ├── cross_model_transfer.py# Platonic Orthogonal Procrustes alignment (R = U V^T)
│   │   ├── moe_graft.py           # MoE router cartography, expert alignment and grafting
│   │   └── weight_merger.py       # TIES, DARE-TIES, SLERP, and Orthogonal Subspace Stacking
│   ├── workflow/
│   │   ├── bayesian_optimizer.py  # TPE / Gaussian Process hyperparameter dose optimizer
│   │   ├── tournament.py          # Multi-Model Tournament Engine with dynamic Elo updates
│   │   ├── long_runner.py         # Resilient resumable benchmark runner with memory watchdog
│   │   ├── parallel_swarm.py      # Multi-worker M4 Max exploration swarm across unified memory
│   │   └── continuous_rsi_orchestrator.py # Autonomous multi-generation loop with dynamic ETA
│   ├── benchmarks/
│   │   ├── external_evaluator.py  # Benchmark loaders (GSM8K, MATH-500, IFEval, ARC, HumanEval)
│   │   ├── gui_and_hard_agent.py  # GUI grounding, DOM accessibility resolution, Olympiad math
│   │   ├── leaderboard_tracker.py # Live LMSYS & OpenLLM scraper with offline fallback
│   │   └── model_registry.py      # Deep architectural cards for 62+ foundation models
│   ├── export/
│   │   └── report_exporter.py     # Publication-grade PDF dossiers (ReportLab) & Hugging Face cards
│   └── web/
│       ├── server.py              # Starlette/FastAPI daemon on port 8437 (SSE stream, action endpoints)
│       ├── dashboard.html         # Widescreen 6-tab flight cockpit + slide-out activity drawer (Cmd+L)
│       └── showcase_runner.py     # 3-Way head-to-head comparison runner (Base vs Champ vs Frontier AI)
└── tests/                         # 25 automated test modules (309 tests, 100% pass)
```

---

## 2. Web Cockpit Architecture & API Wiring

The dashboard runs on `http://127.0.0.1:8437` with loopback host-header guards:

| Endpoint | Method | Purpose |
| :--- | :---: | :--- |
| `/` | `GET` | Serves widescreen `dashboard.html` with 6 consolidated tabs and side drawer. |
| `/api/status` | `GET` | M4 Max hardware specs, peak memory, metal latency, active model, and stats. |
| `/api/rsi/status` | `GET` | Model-agnostic RSI status: current generation, active suite, wattage, dynamic ETA. |
| `/api/rsi/logs` | `GET` | Streaming log lines from `jimmy_live.log` or flight recorder. |
| `/api/rsi/start` | `POST` | Triggers background `ContinuousRSIOrchestrator` on Apple Silicon Metal. |
| `/api/rsi/stop` | `POST` | Sends graceful SIGINT/SIGTERM interruption signal to active orchestrator. |
| `/api/stream` | `GET` | Real-time Server-Sent Events (SSE) emitting `telemetry`, `jimmy_status`, and `log_line`. |
| `/api/action/run_benchmark` | `POST` | 100% Ground-Truth batch execution on Metal with Wilson 95% CI and paired SE. |
| `/api/action/simulate_steering` | `POST` | Live MLX SVD on CPU stream computing real Frobenius and spectral norms in ~335ms. |
| `/api/showcase` | `GET` | 3-Way head-to-head outputs (Base Gemma 4B vs Champion 4B vs Frontier AI). |
| `/api/tournament` | `GET` | Tournament Elo standings, head-to-head win/loss/tie matrix, and Pareto coordinates. |
| `/api/storage/breakdown` | `GET` | Real-time disk storage audit: checkpoints, exports, candidate patches, free disk. |
| `/api/storage/prune` | `POST` | Safe pruning of prunable exports and patches while strictly locking champions. |

---

## 3. Flight Recorder Database Schema (`ledger/flight_recorder.db`)

SQLite3 in Write-Ahead Logging (`PRAGMA journal_mode=WAL`) mode:

1. **`experiments`**:
   - `run_id` (PRIMARY KEY, e.g. `flight_jimmy_g1_gsm8k_20261105_...`)
   - `model_name`, `generation`, `suite`, `accuracy`, `base_accuracy`, `net_gain`
   - `rescues_count`, `regressions_count`, `pareto_verdict`, `duration_sec`, `timestamp`
2. **`tournament_standings`**:
   - `candidate_id` (PRIMARY KEY, e.g. `jimmy_zero_regression_champion`)
   - `elo`, `matches_played`, `wins`, `losses`, `ties`, `accuracy`, `latency_ms`
3. **`tournament_matches`**:
   - `match_id`, `candidate_a`, `candidate_b`, `suite`, `winner`, `elo_delta`, `timestamp`
4. **`turns`**:
   - `turn_id`, `hypothesis`, `tensor_key`, `dose_alpha`, `rank`, `kl_divergence`, `status`

---

## 4. CLI & MCP Tool Registry (Gen 11 Consolidated)

### 4.1 CLI Commands (`bender <command>`)

| Command | Subcommands / Options | Primary Function |
| :--- | :--- | :--- |
| `bender evoedit` | `--model`, `--layers`, `--alpha`, `--historical-cache` | Cascaded multi-layer knowledge surgery using $1/\|S\|$ residual budget scaling and sequential activation recalibration. |
| `bender graft` | `--donor`, `--recipient`, `--donor-layer`, `--recipient-layer`, `--k`, `--alpha`, `--sinkhorn-reg` | 128-neuron entropic optimal transport grafter soft-aligning expert neurons across layers or models. |
| `bender radar` | `--model`, `--output` | Generates official 7-suite Pareto benchmark radar charts (Base Gemma vs Jimmy Champion). |
| `bender notebook` | `status`, `diff`, `export`, `package` | Gemini Hub Notebook manager syncing with Google Gemini notebook exports and packaging markdown sources. |
| `bender brand` | `generate-cards`, `hero-banner`, `sync-hf` | Generates Luis Machado pearl/graphite branded SVG cards, animated SVGs, and Hugging Face banners. |
| `bender eval` | `--suite`, `--model`, `--trials` | Ground-truth autoregressive evaluation across GSM8K, MATH-500, ARC, HumanEval, IFEval, GSM-Symbolic, and LiveCodeBench. |
| `bender consolidate`| `--model` | Automated pipeline updating and verifying all outputs, cards, banners, and HF bundles. |
| `bender notes` | `--add`, `--list`, `--export` | Episodic memory CLI for querying, adding, and exporting RSI architectural findings to `RSI_GROUND_TRUTH_PLAYBOOK.md`. |

### 4.2 MCP Server Tools (`src/bender_bench/mcp_server.py`)

All CLI capabilities are exposed over standard MCP JSON-RPC for agentic pairing:
- `run_evoedit_cascade`: Multi-layer cascade surgery with historical key protection.
- `graft_top_k_neurons_sinkhorn`: Entropic OT neuron alignment and targeted row grafting.
- `run_full_benchmark_suite`: 100% ground-truth evaluation across 7 standard suites plus GSM-Symbolic and LiveCodeBench.
- `get_system_telemetry`: Real-time Apple Silicon M4 Max Metal RAM and thermal telemetry.
- `inspect_flight_recorder`: Live query of tournament Elo and experiment historical records.

### 4.3 Automated Test Suite
- **Status**: 330/330 tests passing across 26 test modules (`pytest`).
- **Coverage**: Mathematical nullspace projections, SVD windowing, Sinkhorn OT solver, least-squares 4-bit quantizer, Pareto gating, multi-layer cascade execution, and CLI command dispatch.

