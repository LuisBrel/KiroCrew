---
name: bender-bench
description: Operate and inspect the Bender-Bench Weight-Space Programming & 4-Cohort Parallel RSI Swarm cockpit via KiroCrew.
---

# Bender-Bench KiroCrew App Skill

The `bender-bench` KiroCrew app connects to the local Bender-Bench Cockpit daemon (`http://127.0.0.1:8420`).

## Core Capabilities
1. **Live 4-Cohort Parallel RSI Swarm Telemetry**:
   - Reads `ledger/proto_status.json` (`outputs/proto/02_findings_and_evaluations/proto_status.json`) and `ledger/proto_live.log`.
   - Tracks `tokens_processed`, `tokens_per_second`, `current_generation`, `current_sample_idx`, and M4 Max wattage/memory.
2. **Two-Stage Funnel & Zero-Regression Gate**:
   - Stage 1 screens 8 orthogonal weight-surgery candidates across 4 cohorts (`pure_svd`, `pure_dual`, `pure_graft`, `hybrid`) on 15 samples.
   - Stage 2 verifies the top finalist on 50 target samples + 50-sample anchor suites (`IFEval`, `ARC-Challenge`, `MATH-500`) with 0.0% regression tolerance.
3. **Fast Sharded Neural Surgery Kernels (`/simulate_steering`)**:
   - Slices physical safetensors shards in ~2ms via `model.safetensors.index.json` and runs SVD/Procrustes/Sinkhorn/Hybrid kernels on M4 Max Metal.
