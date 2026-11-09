# Bender-Bench KiroCrew App (`bender-bench`)

Installable KiroCrew App for monitoring and operating the **Bender-Bench** Weight-Space Programming & 4-Cohort Parallel RSI Swarm cockpit (`http://127.0.0.1:8420`) locally or remotely through a KiroCrew tunnel.

## Features
- **Live 4-Cohort Swarm Telemetry**: Generation counter, sample batch progress, cumulative pipeline token counter (`tokens_processed`, `tok/s`), and Apple Silicon M4 Max wattage/memory telemetry.
- **Project Switcher**: Switch between **Proto** (`NVIDIA Nemotron 3.5 Lightning`) and **Jimmy** (`Gemma-4 31B`).
- **Physical MLX Surgical Kernel Simulator**: Execute Cohort 1 (`pure_svd`), Cohort 2 (`pure_dual`), Cohort 3 (`pure_graft`), and Cohort 4 (`hybrid`) weight kernels in ~2ms via sharded `safetensors.safe_open`.
- **Live Activity Log Stream & Organized Reports Vault**: View live evaluation logs and organized generation scorecards.

## Installation in KiroCrew
```bash
kiro-crew apps install ./bender-bench --dev
kiro-crew apps enable bender-bench
kiro-crew apps doctor bender-bench
```
