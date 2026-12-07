# AI Research Bench KiroCrew App (`ai-research-bench`)

Installable KiroCrew App for monitoring and operating the unified **AI Research Bench** engine (`$AI_RESEARCH_BENCH_ROOT` via `data/config.json` or bundled `./engine`) — Weight-Space Programming, 4-Cohort Parallel RSI Swarm, 15-Suite MLX Benchmarks, and live Neural Surgery Worker (`http://127.0.0.1:8437`) — locally or remotely through a KiroCrew tunnel.

## Architecture
- **Plane 1 — Gateway Backend (`backend/server.py`, Python 3.12 stdlib)**: Runs inside KiroCrew Core, verifies signed principals (`X-KiroCrew-Proxy`), reads disk-backed scorecards/logs/reports/papers directly from `engine/`, and bridges live MLX compute to the worker.
- **Plane 2 — MLX Worker (`engine/src/ai_research_bench/web/server.py`, Python 3.13 `mtplx` venv)**: Loopback daemon on `127.0.0.1:8437` for live BF16 safetensors slicing, SVD/Procrustes/Sinkhorn/Hybrid surgical kernels, and ground-truth evaluation flights.
- **Configuration Precedence**: Environment variables (`BENDER_BENCH_ROOT`, `BENDER_MLX_PYTHON`, `BENDER_BASE_MODEL_PATH`, `BENDER_WORKER_HOST`, `BENDER_WORKER_PORT`) > `data/config.json` > `~/.config/bender-bench/config.json` > bundled `./engine` defaults (template in `data/config.example.json`).

## Using the workspace

Select a focused campaign in the workspace header. Use comparison to inspect other campaigns alongside it. The focused campaign continues to determine which experiment a run, scorecard, or Harkness draft refers to. The MLX worker, model inventory, and machine storage are shared resources.

Use **Manage** to deprecate a campaign, request archival, or restore it to active. Historical campaigns stay available in the switcher and Library. Deprecation and archive requests pause new swarm launches. Archive requests save a status for follow-up and keep the original files available.

| Section | What to do |
| --- | --- |
| **Workspace** | Check campaign activity, receipts, and pipeline actions under Overview. See plans and supporting evidence under Research directions. Drive sync reports changes to the source files. Refresh changed sources in NotebookLM when prompted. |
| **Experiments** | Review saved scores under Benchmarks or run checkpoint preflight under Weight Lab. A `cache_miss` means the requested cached evidence is unavailable. |
| **Library** | Browse campaign and shared documents. Open Markdown or expandable JSON, view the source, or stage a draft from the selected document. |
| **Storage** | Inspect shared disk and memory, review cleanup candidates, and restore verified Drive backups. Checkpoint restores run in the background. Keep the campaign active only once its required local checkpoints have been restored. |

Open **Assistant** from any Bench view. Use the resize handle or its arrow keys to adjust the dock. Harkness uses the local Studio session and supports approved workspace changes. Antigravity uses a separate, text-only conversation in Ask and Plan. The KiroCrew Conductor uses its own native conversation for the selected campaign and an explicitly pinned Antigravity model. A provider selection leaves the other provider's conversation available when you return to it.

On an existing KiroCrew installation, **Review permissions** opens the Bench app details if native Conductor chat needs approval. The requested paths cover the Bench Conductor service and the Bench Conductor slots. Chat updates use KiroCrew's own-slot signal when available and refresh the same embedded transcript.

Open **Workspace → Harkness research** for the same topic catalog and run history as Harkness Studio. **Status** reports local serving and adapter promotion. **Research knowledge** searches the illustrated topics and the document vault. **Graph** lets you search entity names and aliases, follow one or two hops, and select a relationship to inspect its direction and source. **Architecture** walks through a selected checkpoint or trained design from token ID to vocabulary scores. Select a layer or a connecting arrow to see its evidence, or save the interactive figure for offline use. **Experts** inspects routed layers and tensor headers on a selected checkpoint. **Evaluations** compares local checkpoints or serving routes, applies an expert mask to an isolated candidate, and scores the same workspace-reading tasks across registered harnesses. Each run records the selected targets and scoring protocol.

Use **Harkness research → Architecture** to follow a checkpoint from token embeddings through physical layers to token scores. Select a component for an explanation and its configuration or tensor evidence. Choose a comparison base to inspect differences. The gallery also includes verified shared-weight runs from Harkness and custom designs trained with **Build a custom decoder**. Opening a diagram reads metadata and leaves inference unloaded.

The assistant selector offers **Harkness RSI** for local models, **Harkness · Antigravity cloud** for cloud models with Harkness tools and workspace approvals, and **Antigravity CLI** for a text-only conversation. These providers keep separate conversation histories. The protected cloud route sends the conversation, project context and requested tool results to the selected provider. The model selector displays the efforts advertised by each route.

In **Notebook**, ask about local research documents and open the matching source excerpts. The NotebookLM link shows the configured remote notebook. Its import verification is recorded separately from local answers and Drive sync. In Harkness, **Terminal → Start terminal** runs the real Textual interface in the same dock.

## Troubleshooting
- **Port `8437` vs `8420`**: Bender-Bench uses `127.0.0.1:8437` so it never collides with `RSI-Harkness` on `8420`.
- **`unknown` telemetry**: Shown intentionally when no live swarm status file or host power metric is present (synthetic fallbacks are disabled).
- **`422 weights_unavailable`**: Selected model has config metadata only or missing `.safetensors` shards on disk.

## Features
- **Live 4-Cohort Swarm Telemetry**: Generation counter, sample batch progress, cumulative pipeline metrics (`tokens_processed`, `tok/s`), and Apple Silicon hardware/power telemetry (`unknown` when host telemetry is unavailable).
- **Project Switcher**: Switch between research campaigns (including **Proto** and **Jimmy**).
- **Physical MLX weight inspection**: Measure four edit operators (`pure_svd`, `pure_dual`, `pure_graft`, and `hybrid`) on a tensor sliced from the selected `safetensors` checkpoint. Paired behavioral experiments and serving qualification have separate receipts.
- **Benchmarks, Consolidated Vault & Storage**: Filter 75+ evaluation runs, browse consolidated research notes and scorecards (`engine/docs/research_notes/`), and inspect/prune build artifacts.

## Installation in KiroCrew
```bash
kirocrew app install ./ai-research-bench
kirocrew app enable ai-research-bench
```
