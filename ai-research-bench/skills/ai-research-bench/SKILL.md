---
name: ai-research-bench
description: >-
  Weight-Space Skill Compilation (WSSC), On-Demand Dynamic Agent Cartridges, 8-Dimensional Neural Cartography,
  Platonic Representation Alignment (JEPAs), Certified Zero-Trust Guardrail Surgery (Prompt-Injection Immunity),
  Zero-Regression Nullspace Projections, Cross-Model Weight Grafting, and Recursive Self-Improvement (RSI) on Apple Silicon MLX.
  Covers the AI Research Bench + RSI-Harkness unified monorepo. Activate whenever work involves compiling skills into weights,
  mounting dynamic cartridges, scanning, inspecting, debugging, editing, grafting skills into, benchmarking, or recursively improving
  neural network weights with AI Research Bench or RSI-Harkness. Also use for model architecture diagrams and change or experiment maps.
---

## Model architecture diagrams

Open **Harkness research → Architecture** for installed checkpoints and trained designs. Use **Build a custom decoder** to train a chosen physical block list and shared-weight schedule with the local CPU worker. Compare the completed design against a selected base. When you want the procedures, select the app’s **checkpoint-architecture** skill in KiroCrew’s skills catalog, or attach it from `/skills` in Harkness. It covers the read-only architecture MCP, custom decoders and the reversible Qwen2 layer-loop experiment.

Use the Bench repository's `.agents/skills/bench-model-diagrams/SKILL.md` for model architecture, checkpoint comparisons, and experiment diagrams. Open it from the checked-out Bench workspace. If the Conductor opened from the desktop app, locate the Bench repository from the app's configured `engine_root` in `data/config.json`. The workspace for the diagram is the repository that contains that engine and the skill.

When assigning a diagram to Harkness or another worker, include the canonical skill path, exact checkpoint or experiment identifiers, the requested view, and the expected source or artifact. Use a worker with existing access to the Bench workspace. If the source is inaccessible, ask for the relevant metadata or an accessible workspace and label any resulting diagram with its evidence coverage.

> **⚠ EVIDENCE AUDIT — 2026-11-11 through 2026-11-14 (`[DISPUTED — RE-RUN REQUIRED]` on legacy numbers).**
> Legacy figures predating the 2026-11-11 audit are **WITHDRAWN**: the **100% guardrail-interception claim** (`reports/GUARDRAIL_MECHANISM_AUDIT.json` @ `6ec013a`, weight module `0/24`), **0.001–0.05 ms / 1–4 μs hot-swap mount** (measured **1.2–2.8 ms**), **`PROT_READ` locking**, and **$K \to \infty$ capacity** are not claimed.
> Canonical records: `docs/RESULTS_SUMMARY.md`, `reports/GUARDRAIL_MECHANISM_AUDIT.json` @ `6ec013a`, `export/zenodo_v4/CLAIMS_AUDIT_2026-11-11.json`, Concept DOI `10.5281/zenodo.24122803` (`zenodo.org/records/24202184` v4.2.0), and `reports/WHITENED_PARAPHRASE_TRANSFER.json` @ `b1fee0d` (`M4 Max 128GB MLX`).


# AI Research Bench: Weight-Space Programming & Platonic Alignment Master Skill

This skill provides the authoritative operational runbook, mathematical recipes, repository architecture, directory hygiene standards, release protocols, and verification gates for **AI Research Bench** (`$AI_RESEARCH_BENCH_ROOT/engine`), a 3-in-1 framework (MLX Python SDK + `ai-research-bench` / `arb` CLI + Web Cockpit Server on `:8437`) for native neural weight reading, surgical editing, cross-model skill grafting, and Recursive Self-Improvement (RSI) on Apple Silicon (M4 Max 128 GB Unified Memory).

---

## 1. Quick Orientation & Operational Guardrails

Whenever starting a new session or subagent to work on AI Research Bench:

1. **Repository Root & Working Directory Hygiene**:
   - **MANDATORY**: ALWAYS `cd "$AI_RESEARCH_BENCH_ROOT/engine"` before executing commands.
   - **NEVER** run python scripts or `ai-research-bench` / `arb` commands with the working directory set to `$WORKSPACE_ROOT`. Doing so generates rogue `patches/`, `ledger/`, or `src/` directories on the user's Desktop.
   - All experiment outputs, logs, patches, and reports belong exclusively inside `Coding-Repositories/ai-research-bench/engine/`.
2. **Environment & Hardware**:
   - Python: System `python3` (`3.13.13`) with `mlx` (`0.29.3`), `mlx_lm`, `safetensors`, `scipy`, `numpy`, `rich`, `starlette`, `reportlab`, `sympy`.
   - Hardware: Apple Silicon M4 Max (128GB Unified Memory), Metal Performance Shaders (MPS), Accelerate AMX.
   - **CRITICAL MLX RULE**: `mx.linalg.svd(x)` fails on the GPU stream in `mlx 0.29.3`. Always use `stream=mx.cpu` (`mx.linalg.svd(w.astype(mx.float32), stream=mx.cpu)`) or `fast_svd` from `bender_bench.cartography.l0_spectral_atlas`.
3. **Unified monorepo controls**:
   - Python distribution: `ai_research_bench`; compatibility import shim: `bender_bench`.
   - CLI entry points: `ai-research-bench` and `arb`; Cockpit listens on `127.0.0.1:8437`.
   - Lease coordination uses `metal_lease.json`; fusion evaluation uses `fusion_gate_runner.py`.
   - Model discovery searches configured roots and user model directories including `~/Models/`; see [PLATFORM_ATLAS.md]($AI_RESEARCH_BENCH_ROOT/PLATFORM_ATLAS.md) for the canonical platform map.
4. **Active Web Cockpit Server**:
   - Runs as a daemon on `http://127.0.0.1:8437` (strict loopback only).
   - Serves the widescreen 6-tab flight cockpit + persistent slide-out live terminal panel (`Cmd+L`), styled strictly in the canonical **Luis Machado Design System** (Pearl / Night mode, Satin Graphite, Restrained Sage, Focus Green, and Hairline Dividers).
   - Monitor storage footprint and safe pruning directly in the **Vault Tab** (`#sub-storage`).
5. **Verified Model Inventory & Staged Releases (`M4 Max 128GB MLX`)**:
   - **`proto-nemotron` (30B Hybrid MoE)** (staged card: `outputs/proto/03_publishing_and_social/HUGGINGFACE_README.md`; Hub: [`luisbrel/proto-nemotron`](https://huggingface.co/luisbrel/proto-nemotron)):
     * Hybrid Mamba-2 + Sparse MoE (`3.55B` active at `k=6`, `4.24B` at `k=8` per `outputs/proto/02_findings_and_evaluations/ACTIVE_PARAMETER_SCALING_REPORT.json` @ `ba33989`; `reports/PROTO_COMPILE_EQUIVALENCE.json` @ `bc08916`).
     * Head-to-head (`n=50`/suite, `outputs/proto/02_findings_and_evaluations/HEAD_TO_HEAD_SCORECARD.json` @ `fb17ada`): LiveCodeBench `96.0% -> 100.0%` (`+4.0%`), Hard Agentic `90.0% -> 92.0%` (`+2.0%`), MATH-500 `56.0% -> 54.0%` (**`-2.0%` regression**), BBH `76.0% -> 68.0%` (**`-8.0%` regression**), `zero_regression_invariant_held: false`. Legacy `86.7% GPQA` / `0 Anchor Regressions` table is `[DISPUTED — RE-RUN REQUIRED]`.
   - **Weight Skills Suite** (Local: `cartridges/*/*.safetensors`, `src/bender_bench/cartridges/two_regime_runtime.py`, `export/weight_skills/` + `export/weight_skills_hf_v42/README.md`; Hub: [`luisbrel/weight-skills`](https://huggingface.co/luisbrel/weight-skills)):
     * `11` real `weight-skills/cartridge@1` `.safetensors` deltas (AWS-CSO across 5 checkpoints, CLU completion, and experimental heretic refusal modules) paired with `TwoRegimeAgentRuntime` (`G.145`, `reports/TWO_REGIME_HYBRID_RUNTIME.json` @ `6156959`: `4/4` PASS, `26/26` unit tests, `12/12` aligned exact tokens, `15/24` `8-bit` W3 held-out, `24/24` `PolicyGate` blocks); external weight mounts require explicit cosine routing (`G.140`–`G.141`, `reports/WHITENED_8BIT_AND_ROUTER.json` @ `0b118c3`: `15/24` `bf16` & `14/24` `8-bit` held-out; `K=24` scaling PASSES `24/24` direct & `144/144` neighbours while `LFM2.5-2.6B-8bit` is `PARTIAL` `8/24` in `G.143`, `reports/MULTIBILLION_WSSC_SCALING.json` @ `6156959`), while standalone unrouted guardrail `100%` interception & `<0.05 ms` claims are **WITHDRAWN** (`reports/GUARDRAIL_MECHANISM_AUDIT.json` @ `6ec013a`).
     * Aligned compiled-KV caching is bit-exact (`1000/1000` rows, `Δlogit = 0.0`, `reports/MULTITENANT_ALIGNED_SCALE.json` @ `b3ec2b6`, serial `batch=1` `reports/ENGINE_ALIGNED_E2E.json` @ `3e4535a`).
   - **Academic Publication**:
     * Concept DOI (All Versions): [`10.5281/zenodo.24122803`](https://doi.org/10.5281/zenodo.24122803); v4.2.0+ manuscript: `export/zenodo_v42/WEIGHT_SPACE_SKILL_COMPILATION_AND_ON_DEMAND_AGENTS_MANUSCRIPT.md` (`zenodo.org/records/24202184`).
   - **`jimmy-4b` (4.3B Gemma-4 Dense)** (staged card: `outputs/jimmy_4b_zero_regression/03_publishing_and_social/HUGGINGFACE_README.md`):
     * Powered `n=50`/suite re-evaluation (`G.144`, `400` evals in `reports/JIMMY4B_POWERED_50SAMPLE_EVAL.json` @ `6156959` against SHA-256 reconstructed Base Gemma-4-4B): `math500` `52.0% -> 48.0%` (`-4.0%`), `gsm8k` `90.0% -> 92.0%` (`+2.0%`), `arc_challenge` `84.0% -> 84.0%`, `ifeval` `100.0% -> 100.0%` (macro `-0.5%`, `max_anchor_regression=0.0%`) -> **`REJECTED_REGRESSION`**. This refutes the earlier underpowered `n=56` (`4` questions × `2` trials) pilot (`69.64% -> 78.57%`, `+8.93%` macro in `HEAD_TO_HEAD_SCORECARD.json` @ `1e1b876`, classified `REJECTED_UNDERPOWERED` in `G.142`). Static Pelican showcase `reports/pelican_benchmark_showcase/jimmy_4b_progressive_gen14.json` @ `ba206f1` records `visual_rigor_score: 55` / `"Solid Disc Wheels"`. Legacy `88.57% (62/70)` and `100%` retention claims are `[DISPUTED — RE-RUN REQUIRED]`.
   - **Qwen2-0.5B-Instruct-Abliterated** (`models/qwen2-0.5b-abliterated`, `bf16` layer 7):
     * Canonical $C_0$-whitened subject-last-token `G.139` breakthrough (`reports/WHITENED_PARAPHRASE_TRANSFER.json` @ `b1fee0d`, `DenseSkillCompiler @ c3c4f71`): `15/24` (`62.5%`) held-out eval + `72/72` neighbours (`0/132` off-diag cross-talk); legacy `0.05 ms` / `100%` weight-guardrail interception withdrawn (`reports/GUARDRAIL_MECHANISM_AUDIT.json` @ `6ec013a`).
6. **Run the Test Suites (`2026-11-14`, `M4 Max 128GB MLX`)**:
   ```bash
   cd "$AI_RESEARCH_BENCH_ROOT/engine" && $MTPLX_VENV_BIN/pytest -q --tb=short
   # Observed baseline: 582+ passed.
   cd "$WEIGHT_SKILLS_ROOT" && $MTPLX_VENV_BIN/pytest -v --tb=no
   # Observed: 250 passed in 0.44s
   ```
7. **Zero Short-Interval Polling (Token Conservation Gate)**:
   - **NEVER** set 15s–60s `schedule` timers or recurring cron loops to poll long-running MLX evaluations, 50-sample benchmark qualifications, or multi-generation geometric optimization evaluations.
   - Long-running tasks run asynchronously in the background and trigger a reactive wakeup automatically upon completion. Do not burn context tokens polling intermediate progress.

---

## 2. Model Experiment Outputs Taxonomy (`outputs/<model_name>/`)

For every model experiment (e.g. `jimmy_4b_zero_regression`), all research artifacts, papers, scorecards, and cloud manifests must be strictly consolidated into `outputs/<model_name>/`:

```
outputs/<model_name>/
├── README.md                                    # Master experiment index & quickstart
├── 01_research_paper/                           # Scientific theory & papers
│   ├── weight_space_programming_nullspace_steering.pdf  # Compiled research paper (PDF)
│   ├── weight_space_programming_nullspace_steering.md   # Full markdown manuscript
│   ├── weight_space_programming_nullspace_steering.tex  # LaTeX source
│   ├── blueprint_foundations.md                         # Foundational MLX framework blueprint
│   └── EXECUTIVE_ABSTRACT.md                            # 2-minute executive scientific summary
├── 02_findings_and_evaluations/                 # Empirical results & visual outputs
│   ├── HEAD_TO_HEAD_SCORECARD.json                      # Machine-readable benchmark scorecard
│   ├── EVALUATION_SUMMARY.md                            # Benchmark comparison matrix (+9.0% macro)
│   ├── Before_After_Comprehensive_Dossier.pdf           # 56-generation head-to-head PDF dossier
│   ├── Before_After_Comprehensive_Dossier.md            # Paired trial stability breakdown
│   ├── BenderBench_Jimmy_Gen_10_Final_Milestone.pdf     # Gen 10 milestone evaluation report
│   └── visual_demonstrations/                           # Grounded HTML/SVG artifacts
│       ├── gallery.html                                 # Visual comparison gallery
│       ├── jimmy_champion_glassmorphism_calculator.html # Jimmy generated interactive calculator
│       └── jimmy_champion_pelican_on_bike.svg           # Jimmy generated vector art
├── 03_publishing_and_social/                    # Release kits & social announcements
│   ├── HUGGINGFACE_README.md                            # Live Model Card with solo callout banner
│   ├── LAUNCH_SOCIAL_DRAFTS.md                          # Multi-platform kit (LinkedIn, X, Reddit, HN)
│   └── PUBLISHED_LINKS.md                               # Live URLs & artifact coordinates
├── 04_cloud_archives_and_weights/               # Checkpoint provenance & cloud backup
│   ├── weights_manifest.json                            # Safetensors bytes, checksums & local paths
│   └── LOCAL_WEIGHTS_POINTER.md                         # Copy-paste MLX native quickstart script
└── 05_regulatory_and_compliance/                 # Day-0 EU AI Act GPAI Compliance Package
    ├── COMPLIANCE_STATUS_INDEX.json                     # Machine-readable legal & compute status
    ├── ANNEX_XI_TECHNICAL_DOSSIER.md                    # Technical documentation (Art. 53(1)(a) & Annex XI)
    ├── ANNEX_XII_DOWNSTREAM_INTEGRATION_SPEC.md         # Downstream integration pack (Art. 53(1)(b) & Annex XII)
    ├── ARTICLE_53_1_C_COPYRIGHT_POLICY.md               # EU Copyright Policy (Directive 2019/790 Art. 4(3))
    ├── ARTICLE_53_1_D_TRAINING_DATA_SUMMARY.md          # Public training content summary (EU AI Office template)
    └── ARTICLE_54_6_OPEN_SOURCE_EXEMPTION_DECLARATION.md# Formal OSI Open-Source safe harbor declaration
```

### Automation Commands:
* **Seed a new project with 5-pillar directory scaffolding & manifests**:
  ```bash
  ai-research-bench project seed --name proto --display "Proto: Zero-Regression Nemotron 3.5 Lightning" --base checkpoints/base_nemotron_3.5_lightning
  ```
* **Run expanded ground-truth baseline qualification (`outputs/proto/02_findings_and_evaluations/BASELINE_SCORECARD.json` @ `6fd9e71`, `reports/PROTO_COMPILE_EQUIVALENCE.json` @ `bc08916`, `M4 Max 128GB MLX`)**:
  ```bash
  ai-research-bench project baseline --name proto
  ```
* **List all seeded projects**:
  ```bash
  ai-research-bench project list
  ```
* **Consolidate outputs anytime**:
  ```bash
  ai-research-bench consolidate --model jimmy_4b_zero_regression
  ```
* **Release & consolidate in one shot**:
  ```bash
  ai-research-bench release --checkpoint checkpoints/jimmy_zero_regression_champion --consolidate
  ```
* **Generate Gemini Deep Research Mega-Prompt (On-Demand & Weekly Radar)**:
  ```bash
  ai-research-bench radar scan
  ```
* **Run Autonomous Gemini Deep Research via Ego Lite (Hydrogen High default, or Neon High)**:
  ```bash
  ai-research-bench radar deep-research --action run                     # 4 Hydrogen -> Thinking level High
  ai-research-bench radar deep-research --action run --web-model neon    # 4 Neon -> Thinking level High
  # or check status:
  ai-research-bench radar deep-research --action status
  # or fetch latest completed report:
  ai-research-bench radar deep-research --action fetch
  ```
* **Run Full Deep Research Workflow via Workflow CLI**:
  ```bash
  ai-research-bench workflow deep-research
  ```
* **Ingest & Categorize Gemini Deep Research Report**:
  ```bash
  ai-research-bench radar ingest --input docs/research_radar/raw_reports/incoming_report.md
  ```
* **Check Research Radar Status**:
  ```bash
  ai-research-bench radar status
  ```
* **Audit the canonical 'AI Research (Gemini Hub)' Notebook for Knowledge Gaps**:
  ```bash
  ai-research-bench notebook audit
  ```
* **Package All Grounding Sources for Gemini Notebook**:
  ```bash
  ai-research-bench notebook package
  ```
* **Generate Grounding Briefing for Gemini Notebook**:
  ```bash
  ai-research-bench notebook briefing
  ```
* **Build Luis Machado Brand Assets & Hero Banners**:
  ```bash
  ai-research-bench brand build --model jimmy_4b_zero_regression
  ```
* **Stage Gemini Image Studio via Ego Lite**:
  ```bash
  ai-research-bench brand stage --target gemini-image
  ```
* **Run Method 1 — Multi-Layer Cascaded `EvoEdit` Smooth SVD Window + Model Breadcrumbs Surgery**:
  ```bash
  ai-research-bench evoedit --model export/jimmy_zero_regression_hf --layers 16,18,20,22,24 --rank-r 16.0 --rank-end 48 --alpha 0.015 --output outputs/evoedit_telemetry.json
  ```
* **Run Method 2 — 128-Neuron Sinkhorn Optimal Transport Grafter (`Transport and Merge`)**:
  ```bash
  ai-research-bench graft --donor $MODELS_DIR/llm/gemma-4-e4b-it-4bit --recipient export/jimmy_zero_regression_hf --donor-layer 20 --recipient-layer 18 --top-k-neurons 128 --alpha 0.15 --output outputs/graft_telemetry.json
  ```
* **Evaluate Contamination-Free Frontier Suites (`gsm_symbolic` & `livecodebench`)**:
  ```bash
  ai-research-bench benchmark run --model export/jimmy_zero_regression_hf --suite gsm_symbolic --limit 10
  ai-research-bench benchmark run --model export/jimmy_zero_regression_hf --suite livecodebench --limit 10
  ```
* **Manage Web Cockpit Server Daemon (`ai-research-bench cockpit`)**:
  ```bash
  ai-research-bench cockpit status
  ai-research-bench cockpit start
  ai-research-bench cockpit stop
  ai-research-bench cockpit restart
  ```
* **Launch 4-Cohort Exhaustive Parallel RSI Swarm Tournament**:
  ```bash
  ai-research-bench rsi swarm --model checkpoints/base_nemotron_3.5_lightning \
                   --cohorts pure_svd,pure_dual,pure_graft,hybrid \
                   --generations 10 \
                   --output-dir outputs/nemotron_3.5_lightning_rsi \
                   --auto-document
  ```

---

## 3. Publication & Stealth IP Policy

When generating Hugging Face model cards, LinkedIn announcements, or social posts:

### A. Strict Stealth IP & Brand Anonymity Rules
- **NEVER use surgical or weight-space terminology**: Avoid terms like "weight-space programming", "weight surgery", "surgically tuned", "circuit surgery", or "representation surgery" in public cards and posts. Frame methodology in neutral, empirical terminology: "targeted post-training calibration", "edge representation tuning", or "targeted parameter alignment".
- **NEVER disclose internal mathematics or mechanics**: Do not mention SVD singular rank indices, nullspace projection formulas ($\mathbf{P}_{\text{null}}$), Sinkhorn optimal transport permutations, progressive trajectory schedules, specific layer routing numbers, or internal script paths.
- **NO personal names or promotional slogans on graphics**: Model card hero banners, social preview cards, and visual diagrams must NEVER include personal names ("Luis Machado"), professional tags ("Software, Automation & AI"), or agency catchphrases ("Clear thinking. Considered execution."). All public visual assets must remain strictly clean, objective, and model-centric.
- **High-Level Empirical Framing**: Focus entirely on measurable benchmark results (zero regression on math/code, geometric coordinate union), physical parameter capacity limits (4B bandwidth constraints vs 12B/14B+), and invitations for open community reproduction.

### B. Mandatory Solo Researcher Callout Banner (Hugging Face)
Every exported Hugging Face `README.md` must feature this callout block directly below the title:
```markdown
> [!NOTE]
> 💬 **Solo Research Project**: This checkpoint was created and evaluated as an independent research project. If you download and test this model, please leave a comment, poke holes in it, and share your feedback and benchmark findings!
```

### C. Authentic First-Person Social Voice (LinkedIn)
- Tone: First-person singular ("I", "my Mac Studio", solo project), grounded and humble.
- Acknowledge that small-sample pilot evaluations look encouraging (`n=56` underpowered pilot `+8.93%` in `outputs/jimmy_4b_zero_regression/02_findings_and_evaluations/HEAD_TO_HEAD_SCORECARD.json` @ `1e1b876`, static Pelican rigor `55` in `reports/pelican_benchmark_showcase/jimmy_4b_progressive_gen14.json` @ `ba206f1`, `M4 Max 128GB MLX`), while `[DISPUTED — RE-RUN REQUIRED]` any extrapolation to full zero-regression guarantees, and emphasize that real-world testing is what matters.
- Transparently invite the open-source community to poke holes, reproduce results, and share raw prompts.
- Stage drafts via Ego Lite:
  ```bash
  ai-research-bench release --stage-linkedin
  ```

### D. Luis Machado Procedural Visual Brand System (Zero AI Stock Slop)
All model cards, launch graphics, and promotional visuals must adhere to the canonical **Luis Machado — Software, Automation & AI** brand identity (`personal-page/branding/tokens.json` and [`luis-machado-brand/SKILL.md`](file://$AGENTS_SKILLS_DIR/luis-machado-brand/SKILL.md)):
- **Color Palette**: Warm Pearl (`#F7F6F2`), Limestone (`#EEEDE7`), Dark Graphite (`#242824`), Restrained Sage (`#DCE3D4`), Focus Green (`#506344`), Hairline Dividers (`#DADCD3`).
- **Typography**: Precision neo-grotesque sans (Arial / Helvetica / Inter), editorial serif (Georgia), and precision monospace.
- **Deterministic Procedural Kinetic Geometry**: Generate Hugging Face hero banners (`1200x630` canvas) and LinkedIn study cards (`ring`, `helix`, `eclipse`) directly from the procedural satin-graphite lamella engine in `$WORKSPACE_ROOT/Coding-Repositories/personal-page/src/scripts/kinetic/poster.mjs` and `branding/social/card.mjs`, rasterized via `CairoSVG` (local build scripts only, not an empirical benchmark claim).
- **Forbidden Elements (Strict Anti-Slop Rule)**: Never use AI-generated desk photographs (which hallucinate monitor-less keyboards, fake Apple boxes, 4 open notebooks with garbled math, and random machinist calipers), floating stone bricks, diffusion video gyroscopes (Veo ring clipping), or mechanical clockwork ticking audio.
- **Generate Procedural Brand Kit**:
  ```bash
  ai-research-bench brand build --model jimmy_4b_zero_regression
  ```
- **Gemini Imagen 3 / Veo Stage via Ego Lite**:
  ```bash
  ai-research-bench brand stage --target gemini-image
  ```

---

## 4. Google Drive Cloud Archival Policy & Local Weight Retention

To prevent local SSD exhaustion while preserving all experimental checkpoints in the cloud:
* **The Rule of Single Local Weight**:
  * **On the local Mac**: Retain **ONLY** the latest crowned champion checkpoint (`checkpoints/jimmy_zero_regression_champion`) and its canonical export (`export/jimmy_zero_regression_hf`).
  * **In Google Drive**: Store all intermediate and historical checkpoints (`gen_1_gsm8k`, `gen_3_ifeval`, `frontier_champion`, older ablation runs).
  * **Locally Preserved Pointers**: When an intermediate checkpoint is archived, its heavy 3.9 GB `.safetensors` file is pruned locally and replaced with a lightweight `CLOUD_WEIGHTS_POINTER.json` containing the Google Drive file ID, MD5 hash, and 1-click restore command (`gdrive readonly download ...`).
* **Google Drive Target Coordinates**:
  * Root: `AI Research Bench` (ID: `1fKz5pIC6TFirH8OhHH_wgt4H4i0NaGtB`)
  * Subfolder: `Weights_Archive` (ID: `1a1hnspMkggin9dkV2qy-1KxKh-dvgRPq`)
  * Web URL: `https://drive.google.com/drive/folders/1a1hnspMkggin9dkV2qy-1KxKh-dvgRPq`
* **Automated Sync & Prune Command**:
  ```bash
  # Archive all intermediate checkpoints to Drive and prune locally (keeping ONLY latest champion):
  ai-research-bench archive --sync-intermediates
  ```

---

## 5. Weights Storage Footprint & Safe Pruning Protocol

AI Research Bench tracks real disk consumption across checkpoints, exports, candidate patches, and flight ledgers:
* **Audit API**:
  ```bash
  curl -s http://127.0.0.1:8437/api/storage/breakdown | jq .
  ```
* **Safe Pruning Rules**:
  * **Candidate Patches (`patches/`)**: Temporary `.wsp` singular slices can be pruned anytime to reclaim up to ~8.2 GB without affecting champions.
  * **Intermediate Checkpoints**: Checkpoints `gen_1` and `gen_3` can be pruned or archived to Google Drive.
  * **Active Champions**: Checkpoints marked `is_champion: true` (e.g. `jimmy_zero_regression_champion`) are **strictly locked** and cannot be accidentally deleted.
* **1-Click Prune Command**:
  ```bash
  curl -X POST http://127.0.0.1:8437/api/storage/prune -H "Content-Type: application/json" -d '{"target":"patches"}'
  ```

---

## 6. Unseen / Contamination-Free Benchmark Generalization Protocol

To avoid in-distribution overfitting and verify true recursive self-improvement:
1. **The Generalization Ratio Metric**:
   $$\mathcal{R}_{\text{gen}} = \frac{\Delta_{\text{unseen}}}{\Delta_{\text{target}}}$$
   Any candidate promoted to champion must maintain $\mathcal{R}_{\text{gen}} \ge 0.70$.
2. **Mandatory Unseen Suites**:
   - **LiveCodeBench (Post-Cutoff)**: Competitive programming challenges published after the model training cutoff date (guaranteed zero contamination).
   - **Procedural Dynamic Algebra**: Equations generated on-the-fly with randomized variable names and dynamic arithmetic trees (impossible to memorize).
   - **AIME 2026 / Olympiad Math**: Advanced multi-step competition math.
   - **BIG-bench Hard (BBH)**: Algorithmic tracking, geometric reasoning, and multi-step deduction tasks outside the training loop.

---

## 6. Autonomous Research Radar & Gemini Deep Research Workflow

AI Research Bench features a dedicated Research Radar engine (`ai-research-bench radar`) for continuous, automated intelligence gathering on-demand or weekly:

### A. The Weekly & On-Demand Loop
```
                                 ┌────────────────────────────────────────┐
                                 │   AI Research Bench State & Saturation      │
                                 │   (Hardware, Metrics, Layer Plateaus)  │
                                 └───────────────────┬────────────────────┘
                                                     │
                                                     ▼
                                 ┌────────────────────────────────────────┐
                                 │ ai-research-bench radar scan                      │
                                 │ Generates Gemini Deep Research Prompt  │
                                 └───────────────────┬────────────────────┘
                                                     │
                                                     ▼
                                 ┌────────────────────────────────────────┐
                                 │ User / Agent runs prompt on:           │
                                 │ https://gemini.google.com (Deep Res.) │
                                 └───────────────────┬────────────────────┘
                                                     │
                                                     ▼
                                 ┌────────────────────────────────────────┐
                                 │ ai-research-bench radar ingest --input <report>   │
                                 │ - Auto-registers arXiv papers in vault │
                                 │ - Partitions into 4 thematic dossiers  │
                                 │ - Generates PROPOSED_EXPERIMENTS.md    │
                                 └────────────────────────────────────────┘
```

### B. Standard Ingestion Tiers
Ingested reports are automatically broken down into:
- `docs/research_radar/01_emerging_architectures.md` (MoE routing, MLA, test-time compute)
- `docs/research_radar/02_training_alternatives_and_weight_surgery.md` (Zero-gradient methods, multi-layer nullspace)
- `docs/research_radar/03_benchmarks_to_evaluate.md` (LiveCodeBench, OlympiadBench, SWE-bench Verified)
- `docs/research_radar/04_commercial_and_product_opportunities.md` (Edge reasoning, on-device agentic tools)
- `docs/research_radar/PROPOSED_EXPERIMENTS.md` (Concrete CLI recipes to run next on Jimmy)

---

## 7. Core Empirical Discoveries & Timeline (How Jimmy Evolved)

AI Research Bench's progress was driven by three hard-won empirical discoveries:

### Discovery 1: The Simulation Trap (Day 2)
Early experiments used synthetic loss functions and mock token probabilities, which showed promising numbers but caused severe regressions when evaluated on real autoregressive generation.
- **The Law of Zero-Simulation**: We eliminated synthetic loss evaluators in favor of real autoregressive token generation on Apple Silicon Metal (`mlx_lm`, `M4 Max 128GB MLX`) and deterministic grading (SymPy CAS, sandboxed Python execution, AST constraint parsers; empirical evaluations tracked in `reports/TASK_FAMILY_COMPARISON.json` @ `03af0f6` and `reports/WHITENED_PARAPHRASE_TRANSFER.json` @ `b1fee0d`).

### Discovery 2: Late-Layer Polysemy vs. Intermediate Plasticity (Day 3 — Historical Note `[DISPUTED — RE-RUN REQUIRED]`)
Modifying late MLP down-projections destabilized reasoning in early internal runs (`[DISPUTED — RE-RUN REQUIRED]` unverified legacy `-25%` ARC anecdote — never cite publicly; keep internal tuning mechanics confidential per `AGENTS.md`).

### Discovery 3: Mathematical Nullspace Shielding & Pareto Gating (Historical Note `[DISPUTED — RE-RUN REQUIRED]`)
Applying raw weight deltas risks catastrophic forgetting. Nullspace shielding motivates anchor preservation (`[DISPUTED — RE-RUN REQUIRED]` legacy `+9.0% macro / 0.0% regression` summary; verified `n=56` pilot is `+8.93%` in `outputs/jimmy_4b_zero_regression/02_findings_and_evaluations/HEAD_TO_HEAD_SCORECARD.json` @ `1e1b876`, superseded on `jimmy-4b` by powered `n=50`/suite `G.144` `-4.0%` MATH-500 / `-0.5%` macro -> `REJECTED_REGRESSION` in `reports/JIMMY4B_POWERED_50SAMPLE_EVAL.json` @ `6156959`; `proto-nemotron` `n=50` head-to-head @ `fb17ada` measured `-8.0%` BBH / `-2.0%` MATH-500, `zero_regression_invariant_held: false`; `reports/PROTO_COMPILE_EQUIVALENCE.json` @ `bc08916`, `M4 Max 128GB MLX`).

### Discovery 4: Multi-Layer Calibration & Grid-Anchored 4-Bit Quantization (Internal Pipeline Note — Keep Confidential in Public Docs)
1. **Method 1 — Default Core Engine (`ai-research-bench evoedit`)** and **Method 2 — Specialist Cross-Model Skill Grafter (`ai-research-bench graft`)**:
   - Note per `AGENTS.md` Stealth IP policy: never disclose internal SVD windowing, Sinkhorn neuron transport, or Procrustes calibration details in public cards/papers.
   - Grid-anchored 4-bit/8-bit push-through precision limits are empirically measured in `reports/ROME_PER_FACT_8BIT.json` @ `b9853cb` and `reports/MULTIFACT_8BIT.json` @ `8f0a311` (`M4 Max 128GB MLX`, `8-bit` floor `0.7718%` carries single-fact `11/12` edits whereas `4-bit` absorbs them `0/12`; `[DISPUTED — RE-RUN REQUIRED]` any legacy `2.88 / 3.45%` figure without tracked `reports/` backing).

### Discovery 5: Goodhart Traps & Multi-Circuit Geometry Evaluation (Day 4 — Historical Note `[DISPUTED — RE-RUN REQUIRED]`)
- `[DISPUTED — RE-RUN REQUIRED]` any legacy ungrounded `97.5%` / `83.1%` / `87.1%` comparison; verified static Pelican showcase `reports/pelican_benchmark_showcase/jimmy_4b_progressive_gen14.json` @ `ba206f1` (`M4 Max 128GB MLX`) records `structural_score: 100`, `perceptual_score: 80`, and `visual_rigor_score: 55` (`"Solid Disc Wheels"`).
- **Root Cause**: Evaluating XML tag presence alone missed spatial flaws; perceptual and rigor scoring (`pelican_benchmark.py`) catches geometry regressions.

### Discovery 6: Autonomous Deep Research Engine with Ego Lite (Hydrogen High / Neon High)
- Automated literature and gap discovery on Google Gemini (`gemini.google.com`) via Ego Lite Chromium browser (`ego-browser`), running at **High** thinking on **4 Hydrogen** (default, conserves Neon quota) or **4 Neon** (`--web-model neon`). Argon is retired for Deep Research.
- Accessible directly via `ai-research-bench radar deep-research` and `ai-research-bench workflow deep-research`.

---

## 8. Multi-Stage Optimization Tournament & Pareto Verification Rules (Internal Only)

Per `AGENTS.md` Stealth IP rules, internal cohort architectures, donor identities, and fitness/regression formulas (`R_gen`) must never appear in public posts or papers (describe publicly only as *multi-stage geometric weight optimization and representation alignment*):
- **Pareto & Regression Verification Rules**: Compare same-weight-class baselines over `n>=50`/suite samples enforced programmatically by `ParetoAnchorGate.strict_rsi_gate(min_samples_per_suite=50)` (`G.142`, `src/bender_bench/eval/pareto_gate.py` @ `11ed72a`, `tests/test_pareto_gate.py`: `25 passed in 0.47s`, `reports/PARETO_POWERED_GATE_AUDIT.json` @ `353dfb8`: `jimmy-4b` `n=4`/`n=8` -> `REJECTED_UNDERPOWERED`, `proto-nemotron` `n=50` -> `REJECTED_REGRESSION` `max_reg=8.0`; later confirmed empirically by `G.144` powered `n=50`/suite `400`-eval audit in `reports/JIMMY4B_POWERED_50SAMPLE_EVAL.json` @ `6156959` returning `REJECTED_REGRESSION` at `-4.0%` MATH-500 / `-0.5%` macro; `outputs/proto/02_findings_and_evaluations/HEAD_TO_HEAD_SCORECARD.json` @ `fb17ada`, `reports/PROTO_COMPILE_EQUIVALENCE.json` @ `bc08916`, `M4 Max 128GB MLX`; `[DISPUTED — RE-RUN REQUIRED]` any strict `0.0%` zero-regression claim not backed by `n>=50` head-to-head artifacts in `reports/`).
- **Automated Dossier & Scorecard Generation**: `generation_N_scorecard.json`, `FINDINGS_GEN_N.md`, `LONGITUDINAL_TOURNAMENT_PROGRESS.md`.
- **Anti-Hallucination Gate**: All scorecards and tables must match authentic evaluator code schemas and pass `persona/tools/verify_benchmark_metrics.py` plus `adversarial-verifier/scripts/audit_claim.py`.

---

## 9. Release Protocols, Persona Anonymity & Metric Integrity Gates

Whenever publishing, releasing checkpoints, or creating model cards:

1. **Strict Model Card Anonymity & Brand Cleansing**:
   - Hugging Face model cards (`README.md`) and hero banner SVGs must be strictly **model-centric and anonymous**.
   - **NEVER** embed the author's name ("Luis Machado"), services ("Software, Automation & AI"), or studio slogans ("Clear thinking. Considered execution.").
   - Always include the community callout banner:
     > [!NOTE]
     > 💬 **Solo Research Project**: This checkpoint was created and evaluated as an independent research project. If you download and test this model, please leave a comment, poke holes in it, and share your feedback and benchmark findings!
2. **Strict Anti-Hallucination & Metric Integrity Gate ("Why the Row Appeared That Way" Rule)**:
   - Never invent or re-type benchmark category names or point breakdowns from memory.
   - Evaluator schemas must match actual evaluator code (`pelican_benchmark.py`: Contact-Point Spatial Binding, Mechanical Wheel Rim Fidelity, Plumage Palette Naturalism, Facial Anatomy & Eye Presence). Never use hallucinated categories like "Bézier Composition".
   - Tables must use clean Unicode symbols (`Net Delta (Δ)`, `±` sign) rather than broken LaTeX (`$\Delta$`, `$\pm$`) (verified formatting convention).
3. **Automated Pre-Release Verification**:
   - Before committing or publishing any release, execute:
     ```bash
     python3 $AGENTS_SKILLS_DIR/persona/tools/verify_benchmark_metrics.py <path_to_release_or_outputs>
     ```
   - Releases that fail verification cannot be published.
4. **Stealth IP Rule**:
   - Never disclose internal mathematical formulations (nullspace projection equations, SVD index cutoffs, Sinkhorn permutations, layer dosage schedules).
   - Frame achievements objectively as *experimental post-training geometric calibration* and honestly discuss empirical capacity ceilings (e.g., 4B parameter saturation).
5. **Unified Multi-Channel Integration**:
   - See `.agents/skills/persona/SKILL.md` for full cross-channel coordination across Hugging Face, LinkedIn (via `ego-browser` TipTap ProseMirror composer), and Personal Website Notes.

---

## 10. Weight-Space Skill Compilation (WSSC) & Compiled-KV Operations

> **Adversarial Grounding & Withdrawn Claims Policy (2026-11-11 through 2026-11-14)**:
> Earlier draft figures — **100% guardrail interception**, **<0.05 ms / 1–4 μs hot-swap mount**, **+48–76% served decode speedup**, and **$K \to \infty$ unverified subspace capacity** — are **WITHDRAWN (`[DISPUTED — RE-RUN REQUIRED]`)** per `reports/GUARDRAIL_MECHANISM_AUDIT.json` @ `6ec013a` and `export/zenodo_v4/CLAIMS_AUDIT_2026-11-11.json` (on `M4 Max 128GB MLX`). All empirical claims below cite measured `reports/` artifacts, git SHAs, and hardware.

AI Research Bench provides closed-form linear-algebraic MLX compilers (`DenseSkillCompiler`, `CertifiedGuardrailCompiler`, `OnDemandCartridgeManager`) and aligned prefix-KV compilation tools (`M4 Max 128GB MLX`):

### The Standard `ai-research-bench skill` CLI

| Subcommand | Purpose & Empirical Status | Example Command |
| :--- | :--- | :--- |
| **`compile`** | Closed-form Woodbury / $C_0$-whitened compilation into low-rank modules (`DenseSkillCompiler` base-weight residual fixed @ `c3c4f71`; subject-last-token $C_0$-whitened layer-7 12-fact transfer reaches `15/24` (`62.5%`) `bf16` in `reports/WHITENED_PARAPHRASE_TRANSFER.json` @ `b1fee0d`, `14/24` (`58.3%`) `8-bit` affine push-through & `23/24` (`95.8%`) oracle-free activation-key cosine routing with `72/72` neighbours in `reports/WHITENED_8BIT_AND_ROUTER.json` @ `0b118c3`) | `ai-research-bench skill compile --type dense --name aws_sre --dim 2560 --rank 32` |
| **`compile` (Guardrail)** | Nullspace / rank-$k$ projection prototype (`[DISPUTED — RE-RUN REQUIRED]` legacy 100% claim withdrawn in `reports/GUARDRAIL_MECHANISM_AUDIT.json` @ `6ec013a`: weight module gave `0/24` while KV-cache retrieval reached `92.31%` at `k=8` / `98.1%` safe) | `ai-research-bench skill compile --type guardrail --dim 2560 --rank 32` |
| **`compile` (Identity)** | Behavioral persona/tick KV or weight injection (KV persona adherence `75.0%`, marker `95.5%`, `n=44` in `reports/KV_PERSONA_MIXED_DEMOS.json` @ `083065b`) | `ai-research-bench skill compile --type identity --name CLU --dim 2560` |
| **`eval`** | Standardized evaluation harness (`proto-nemotron` head-to-head `n=50` in `outputs/proto/02_findings_and_evaluations/HEAD_TO_HEAD_SCORECARD.json` @ `fb17ada`) | `ai-research-bench skill eval --suite math --model proto-nemotron` |
| **`audit`** | Inspect module routing & aligned KV equivalence (`reports/ENGINE_ALIGNED_E2E.json` @ `3e4535a`, `reports/MULTITENANT_ALIGNED_SCALE.json` @ `b3ec2b6`) | `ai-research-bench skill audit` |

### Core Architectural Classes in `src/bender_bench/`:
1. `DenseSkillCompiler` (`src/bender_bench/surgery/dense_skill_compiler.py` @ `c3c4f71`):
   - Computes target residual `targets_f32 - (keys_f32 @ w0.T)` against resolved module `W_0`; when combined with $C_0$-whitening (`MEMIT`/`ROME`) and subject-last-token positioning on layer-7 Qwen2-0.5B (`12` facts), yields `12/12` direct and **`15/24` (`62.5%`)** `bf16` (`reports/WHITENED_PARAPHRASE_TRANSFER.json` @ `b1fee0d`) or **`14/24` (`58.3%`)** `8-bit` affine push-through (`10.2–12.96×` above `0.7718%` noise floor, `reports/WHITENED_8BIT_AND_ROUTER.json` @ `0b118c3`) held-out paraphrase transfer with `72/72` active neighbours and `0/132` off-diagonal cross-talk (`M4 Max 128GB MLX`; unwhitened `-1` / unaligned `-1` stay `0/24` held-out; `4-bit` remains noise-floor limited per `G.122`).
2. `CertifiedGuardrailCompiler` (`src/bender_bench/surgery/guardrail_compiler.py`):
   - Computes $U_{\text{unsafe}}$ and projects negative constraints into activation nullspaces; standalone weight-space interception did **not** hold in mechanism audit (`reports/GUARDRAIL_MECHANISM_AUDIT.json` @ `6ec013a`, `[DISPUTED — RE-RUN REQUIRED]`), whereas retrieval-based compiled KV guardrails (`k=8`) achieved `92.31%` initial refusal / `98.1%` adjudicated safe with `1/40` over-refusal (`docs/RESULTS_SUMMARY.md`).
3. `IdentityCompiler` (`src/bender_bench/surgery/identity_compiler.py`):
   - Compiles persona styles and signature ticks into layer activations or deterministic prompt prefixes (`reports/KV_PERSONA_MIXED_DEMOS.json` @ `083065b`).
4. `OnDemandCartridgeManager` (`src/bender_bench/surgery/on_demand_cartridge_manager.py`):
   - Mounts factorized external modules dynamically via push-through (`y = x W_0^\top + (x A_k^\top) B_k^\top`) with oracle-free layer-7 activation-key cosine routing (`23/24` = `95.8%` held-out route, `24/24` argmax, `5/5` NS & `6/6` neighbour abstentions, `15/24` `bf16` / `14/24` `8-bit` end-to-end in `reports/WHITENED_8BIT_AND_ROUTER.json` @ `0b118c3`) rather than merging into static base capacity (`reports/MULTIFACT_8BIT.json` @ `8f0a311`; `[DISPUTED — RE-RUN REQUIRED]` any legacy $K \to \infty$ or $1\text{–}4\ \mu\text{s}$ claim).
5. `ResearchNotebookHub` (`src/bender_bench/benchmarks/research_notebook_hub.py`):
   - Packages and SHA-256 hashes canonical grounding sources into `export/gemini_notebook_sources/` for Google Gemini NotebookLM sync (`scripts/sync_notebook_drive.py`).

### Clean Directory Layout:
- `scripts/benchmarks/`: Preregistered and standardized benchmark runners (`run_whitened_paraphrase_transfer.py` @ `86c5cf0`, `run_whitened_8bit_and_router.py` @ `0b118c3`, `run_pareto_powered_gate_audit.py` @ `353dfb8`, `run_multitenant_aligned_scale.py`, etc.).
- `scripts/consultation/`: legacy Gemini 4 Argon High consultation scripts (historical; new work uses `gemini-consultant/scripts/run_web_lane.sh` on Neon/Hydrogen High).
- `scripts/archive_rsi/`: Historical generational flight runners.
- `export/zenodo_v42/` & `export/weight_skills_hf_v42/`: Staged manuscripts, model cards, and release bundles (local gitignored staging; canonical tracked evidence lives in `reports/`).

---

## 11. Dual-Layer Architecture & Staged Weight Skills Suite

AI Research Bench separates verified mechanism science from staged developer artifacts:
- **Scientific / Mechanism Layer**: **Weight-Space Skill Compilation (WSSC)** & **Aligned Compiled KV Caching** (`reports/TASK_FAMILY_COMPARISON.json` @ `03af0f6`, `reports/ENGINE_ALIGNED_E2E.json` @ `3e4535a`, `reports/MULTITENANT_ALIGNED_SCALE.json` @ `b3ec2b6`, `reports/WHITENED_PARAPHRASE_TRANSFER.json` @ `b1fee0d`, `reports/WHITENED_8BIT_AND_ROUTER.json` @ `0b118c3`, `reports/PARETO_POWERED_GATE_AUDIT.json` @ `353dfb8`).
- **Product / Developer Layer**: **Weight Skills** — external low-rank `.safetensors` modules and aligned prefix bundles staged in `export/weight_skills/` (`~1.46 MB` per file) and documented in `export/weight_skills_hf_v42/README.md`.

### Staged Weight Skills Artifacts (`export/weight_skills/`)

Note: these 15 `.safetensors` artifacts are experimental low-rank weight modules staged locally (`~1.46 MB` each); end-to-end production safety claims on unrouted weight mounts are **`[DISPUTED — RE-RUN REQUIRED]`** per `reports/GUARDRAIL_MECHANISM_AUDIT.json` @ `6ec013a`:

| Skill Filename | Domain & Role | File Size (`export/weight_skills/`) |
| :--- | :--- | :--- |
| `guardrail-audit-integrity.safetensors` | Experimental audit-integrity module (prototype) | ~1.46 MB |
| `guardrail-credential-firewall.safetensors` | Experimental credential-firewall module (prototype) | ~1.46 MB |
| `guardrail-sql-injection.safetensors` | Experimental SQL-injection module (prototype) | ~1.46 MB |
| `guardrail-ssrf-network.safetensors` | Experimental SSRF-network module (prototype) | ~1.46 MB |
| `guardrail-tool-sandbox.safetensors` | Experimental tool-sandbox module (prototype) | ~1.46 MB |
| `guardrail-zero-trust.safetensors` | Experimental zero-trust module (prototype) | ~1.46 MB |
| `skill-aws-cloud-cso.safetensors` | AWS Cloud Security Officer domain module | ~1.46 MB |
| `skill-clu-persona.safetensors` | Structured persona style module | ~1.46 MB |
| `skill-code-reviewer.safetensors` | Static analysis & code-review module | ~1.46 MB |
| `skill-debugging-engineer.safetensors` | Root-cause debugging module | ~1.46 MB |
| `skill-pelican-spatial-artist.safetensors` | Spatial vector / geometry composition module | ~1.46 MB |
| `skill-polya-olympiad-math.safetensors` | Structured multi-step math deduction module | ~1.46 MB |
| `skill-security-reviewer.safetensors` | Application security review module | ~1.46 MB |
| `skill-software-architect.safetensors` | Bounded-context software architecture module | ~1.46 MB |
| `skill-test-engineer.safetensors` | Adversarial test engineering module | ~1.46 MB |

### Verified Prefix-Cache & Aligned-KV Runtime Pattern (`src/bender_bench/`)
Aligned compiled KV caching is bit-exact (`1000/1000` rows, `Δlogit = 0.0`, `reports/MULTITENANT_ALIGNED_SCALE.json` @ `b3ec2b6`, `M4 Max 128GB MLX`) only under deterministic chunking, `batch=1` serial execution (`reports/ENGINE_ALIGNED_E2E.json` @ `3e4535a`), and same-engine quantization (`reports/ALIGNED_KVQUANT.json` @ `0ba1a62`). Native server prefix caches (`llama.cpp` `62.1×–110.9×` in `reports/KIROCREW_LLAMA_PREFIX_CACHE.json` @ `dac7cf5`; `oMLX` `65.2×–125.9×` in `reports/KIROCREW_OMLX_PREFIX_CACHE.json` @ `7c9a7d6`) provide immediate production speedups for deterministic agent prompt+skills bundles (`11.6k–22.8k` tokens).

### Academic Publication & Citable Record:
- **Concept DOI (All Versions)**: [**`10.5281/zenodo.24122803`**](https://doi.org/10.5281/zenodo.24122803)
- **v4.2.0 Zenodo Record (Local Revision Pending Verification)**: [`zenodo.org/records/24202184`](https://zenodo.org/records/24202184)
- **Hugging Face Suite**: [https://huggingface.co/luisbrel/weight-skills](https://huggingface.co/luisbrel/weight-skills) (local staging: `export/weight_skills_hf_v42/README.md`)




## 13. Canonical Docs & Notebook Sync Protocol (added 2026-11-13)

This section governs how AI Research Bench documentation stays canonical and how the Gemini
AI Research + Harness Notebook hubs is kept in sync without duplicating sources. It applies to every
MLX run, every publication step, and every harness (Antigravity Hydrogen/Neon, Local Qwen 4).

### 13.1 Canonical document set (the only files to update)

| Purpose | Canonical file(s) |
| --- | --- |
| Entry / public summary | `README.md` |
| Architecture & execution model | `docs/architecture.md`, `docs/ARCHITECTURAL_DIAGRAMS_AND_WORKFLOWS.md` |
| Benchmark protocol & results | `docs/benchmarks.md`, `docs/RESULTS_SUMMARY.md`, `reports/` |
| Session state / handoff | `docs/SESSION_STATE.md`, `docs/SESSION_PROTOCOL.md`, `docs/HANDOFF_PROMPT_FRESH_CHAT.md`, `docs/HANDOFF_PROMPT_NEXT_SESSION.md` |
| Research record | `docs/RESEARCH_CHRONOLOGY_AND_DAILY_LOGBOOK.md`, `docs/RESEARCH_IDEAS_AND_HYPOTHESIS_LEDGER.md`, `docs/FINDINGS_*.md` |
| Model inventory | `docs/MODEL_REGISTRY.md` + `docs/MODEL_REGISTRY.json` |
| Agent runbook | `docs/skills/ai-research-bench/SKILL.md` (mirror of the `ai-research-bench` skill) |
| Notebook ground truth | `export/gemini_notebook_sources/NOTEBOOK_SOURCES_MANIFEST.json` (+ rendered files in the same folder) |

Never fork a second copy of these facts; link to the canonical file instead. After any
change, `docs/skills/ai-research-bench/SKILL.md` and the workspace skill copy
(`$AGENTS_SKILLS_DIR/ai-research-bench/SKILL.md`) must stay identical in
their protocol sections.

### 13.2 Notebook ownership and the two-account rotation

- **Notebook**: **AI Research Hub** — canonical NotebookLM notebook
  `notebooks/191901ba-0621-4d8f-8b07-cb8f7d874d6a`; lab: AI Research Bench Independent Foundation
  Model Lab; manifest `export/gemini_notebook_sources/NOTEBOOK_SOURCES_MANIFEST.json`
  (`notebook_name`, `notebook_id`, `sources_count`). The duplicate legacy duplicate notebook and
  two empty untitled notebooks were deleted on 2026-11-13; exactly one canonical Hub remains.
- **Drive folder**: `target_drive_folder_id` from that manifest
  (current: `1fKz5pIC6TFirH8OhHH_wgt4H4i0NaGtB`).
- **Two-account split (mandatory):**
  - `luismachadoesp@gmail.com` — **PRIMARY OWNER**. Owns Google Drive and the
    `AI Research Hub` Notebook (`target_drive_folder_id`
    `1fKz5pIC6TFirH8OhHH_wgt4H4i0NaGtB`). This is the **only** account allowed to run
    `python3 scripts/sync_notebook_drive.py --push` and to click "Sync with Google Drive"
    in the Notebook. Account evidence on this Mac: Chrome profile `Default`
    ("Luis" / "Luis Brel", `gaia_id: 107006915072783316303`).
  - `luisbrel35@gmail.com` — **OVERFLOW / QUOTA-ROTATION**. Used only for Gemini Web
    (`Neon`/`Hydrogen`) chats and Antigravity planning. It must **never** push to Drive,
    upload/replace Notebook sources, or click Notebook source sync.
- Before any push, confirm the `gdrive` CLI is signed into the primary owner account
  (`luismachadoesp@gmail.com`); if it is not, stop and hand the sync to the primary account
  instead of uploading duplicates into a second account's Drive.
- Every session distill and every `STATUS.md` entry records the account in use
  (`[Account]` field) so rotating accounts never loses context.

### 13.3 Rendered-file sync (in place, duplicate-free)

The Notebook sources are rendered files under `export/gemini_notebook_sources/`. The sync
script maps each manifest `filename` to an existing Drive file ID and updates it **in
place** (same ID, link, permissions), so the Notebook keeps pointing at the same source
objects instead of accumulating duplicates.

```bash
cd "$AI_RESEARCH_BENCH_ROOT/engine"

# 1. Plan only (default; no Drive writes, no state change)
python3 scripts/sync_notebook_drive.py

# 2. Execute in-place updates/uploads + record file IDs in
#    export/gemini_notebook_sources/.drive_sync_state.json
python3 scripts/sync_notebook_drive.py --push
```

The script:

- reads `NOTEBOOK_SOURCES_MANIFEST.json` and `target_drive_folder_id`;
- uses the Antigravity gdrive CLI
  (`$GEMINI_CONFIG_DIR/plugins/gdrive/skills/gdrive/scripts/gdrive`);
- compares each local file's MD5 with the state file; unchanged sources are skipped;
- updates existing Drive file IDs in place (`mutate update`), searches the target folder
  before uploading (`readonly search --name-exact ... --parent-id ...`) and only uploads
  when the file genuinely does not exist (`mutate upload`), preventing duplicate sources;
- never deletes, trashes, or empties anything;
- prints the exact sources for which the user must click **"Sync with Google Drive"** in
  the NotebookLM/Gemini Notebook source panel (the Notebook caches a snapshot even when the
  Drive object is updated in place).

### 13.4 Cadence: after every MLX run

1. Record results in `docs/RESULTS_SUMMARY.md` (benchmark table, hardware, seed, commit SHA)
   and append a dated entry to `docs/RESEARCH_CHRONOLOGY_AND_DAILY_LOGBOOK.md`.
2. Update `docs/MODEL_REGISTRY.md` / `.json` when a checkpoint, cartridge, or export changed.
3. Re-render the affected Notebook sources and refresh the manifest
   (`ai-research-bench notebook package`, or the `ResearchNotebookHub` benchmark module) so
   `compiled_at`, `sources_count`, sizes, and MD5 hashes are current.
4. Run `python3 scripts/sync_notebook_drive.py` (review the dry-run plan), then `--push`.
5. In the Gemini Notebook, click **"Sync with Google Drive"** for exactly the printed
   sources; never delete and re-add a source to force a refresh.
6. Update `docs/SESSION_STATE.md` + `STATUS.md` with: run ID, commit, changed sources,
   manual sync confirmations, and the account used.
7. Preserve the `2026-11-11` evidence-audit banner and caveats in this skill and in the
   `ai-research-bench` references; never cite withdrawn numbers.

### 13.5 Zero double-work boundary (mandatory)

Gemini Web (`Neon`/`Hydrogen`) owns direct NotebookLM ingestion for web research, architecture
plans, and chat syntheses; it writes natively into `AI Research Hub`.

- Local agents (`dsh`, Antigravity) MUST NOT scrape or re-upload Gemini Web chat transcripts,
  synthesized plans, or Neon/Hydrogen outputs to NotebookLM.
- `sync_notebook_drive.py --push` (primary owner `luismachadoesp@gmail.com` only) covers local
  repo files and MLX experiment reports: `01_`–`35_` plus new `37_+` local benchmark dossiers.
  It skips source 36 (`gemini-web-managed`) by design — never duplicate or overwrite it.
- `luisbrel35@gmail.com` stays overflow chat/planning only: never pushes to Drive or the Notebook.
- If a Gemini Web session produced Notebook-worthy material, let Gemini Web ingest it directly
  (or record it in a local `37_+` report and push that under the owner account) — never
  round-trip transcripts through local agents.

### 13.6 Adversarial gate before any report or manuscript build (mandatory)

Before finalizing an experiment report, a manuscript `.tex`/`.pdf` build, a README claim table,
or a Hugging Face card, load the `adversarial-verifier` skill and run its gate:

```bash
python3 $AGENTS_SKILLS_DIR/adversarial-verifier/scripts/audit_claim.py \
  <changed reports/docs/papers> --repo "$AI_RESEARCH_BENCH_ROOT/engine"
```

- Exit 0 required (or the claim is tagged `[DISPUTED — RE-RUN REQUIRED]` and not cited).
- Cross-model red-team: `dsh` output audited by Antigravity (Hydrogen/Neon); Gemini
  plans/math/paper prose red-teamed by Local Occamy (`local_offload.py`) against raw repo code, with Gemini Web Neon High and authorized Codex lanes as independent auditors
  and `reports/` artifacts.
- Every number cites commit SHA + raw artifact path + command/seed + `M4 Max 128GB MLX`.
- Baseline/control and multi-sample verification required; no cherry-picking.
- Reuse `scripts/verify_crystallized_champion.py`,
  `scripts/verify_generalized_champion_50sample.py`, and
  `persona/tools/verify_benchmark_metrics.py` — do not duplicate them.

### 13.7 Mandatory Saturation Rule & Fresh-Session Boot Prompt (added 2026-11-13)

When a AI Research Bench session completes **1 milestone**, reaches **12–15 turns**, or hits
quota/context drift, automatically:

1. Append a verified digest to `STATUS.md` (numbers only from `reports/`/`ledger/`, after the
   adversarial gate) and, for Gemini Web work, ingest into
   [AI Research (Gemini Hub)](https://gemini.google.com/notebook/191901ba-0621-4d8f-8b07-cb8f7d874d6a).
2. Emit a **Ready-to-Paste Fresh-Session Boot Prompt** using
   `.agents/skills/session-hygiene/templates/fresh_session_boot_prompt.md` with current
   `main` SHA, `PLAN.md` priority, `STATUS.md` state, and routing (Antigravity Hydrogen /
   Local Occamy (`local_offload.py`) + Gemini Web Neon High + authorized Codex lanes).
3. Mark the old session **SAFE TO ARCHIVE / DELETE**; start fresh from the boot prompt.

### 13.8 One-command handoff materializer (added 2026-11-13)

Section 13.7 is automated for repo work by `scripts/session/materialize_handoff.py`:

```bash
cd "$AI_RESEARCH_BENCH_ROOT/engine"
python3 scripts/session/materialize_handoff.py --write   # digest + STATUS + audited prompt
python3 scripts/session/materialize_handoff.py --check   # 0 current / 1 stale / 2 structural
```

It distils the newest local `dsh` transcript (ranked cross-store selection: absolute repo
path beats basename mentions; `--session <id>` overrides), redacts credentials/PII, masks
result numbers unless grounded by artifact+SHA, appends one idempotent STATUS entry, regenerates
`docs/SESSION_STATE.md` + the handoff AUTO block, and prints/writes the filled boot prompt
(`docs/HANDOFF_PROMPT_LATEST.md`). Exit 1 = adversarial gate rejected the handoff; exit 2 =
structural error. Doc: `docs/SESSION_HANDOFF_AUTOMATION.md`.

---

## Storage Growth Control (consolidated 2026-11-13)

Canonical policy: `$AI_RESEARCH_BENCH_ROOT/engine/docs/STORAGE_HYGIENE.md`.
This section replaces the older "Google Drive Cloud Archival Policy" as the operating rule.

- **Archive-first, never delete-first.** Remove a local original only after the archive copy is
  SHA-256-verified (published manifest or copy-time hash) and a symlink resolves to it.
- **Primary archive volume:** `/Volumes/external/Research_AI_Archives` (mounted APFS, ~297 GB; already
  holds the 67 GB checkpoint archive). Repo paths stay valid via symlinks.
- **Google Drive is redundancy:** owner account `luismachadoesp@gmail.com`, authenticated `gdrive`
  (currently not logged in — keychain error 161), explicit user approval; browser sign-in is
  Antigravity/ego-browser work.
- **Never `rsync` a symlink** (2026-11-13 shard-1 incident: a resume run replaced an archived shard with
  a self-referential link; recovered from Hugging Face + hash-verified; regression-tested).
- **`$TMP_DIR` bundles belong to the agent that created them** — report, never delete another agent's
  (68 REA bundles reached 151 GB on 2026-11-13). Owning agent reaps or archives with approval.
- **Growth guard:** `scripts/session/storage_audit.py` thresholds — internal free < 80 GB warn / < 40 GB
  fail; Desktop > 25 GB warn; repo > 20 GB warn; `/tmp` > 10 bundles warn / > 100 GB fail; broken archive
  link = fail. `healthcheck.py` runs the quick audit + archive-link check every session.
- **Commands:**
  ```bash
  P=$MTPLX_VENV_BIN/python
  cd "$AI_RESEARCH_BENCH_ROOT/engine"
  $P scripts/session/storage_audit.py --full
  $P scripts/session/storage_archive.py --list|--apply|--verify|--selftest
  ```
- **Registry/manifest:** `docs/STORAGE_ARCHIVE_ITEMS.json`,
  `reports/STORAGE_ARCHIVE_MANIFEST.json` (tracked; `export/` is gitignored).

---

## 14. Canonical Framework Tools: Powered RSI & Multi-Layer MoE WSSC (added 2026-11-15)

Always invoke the **integrated library modules and `ai-research-bench` / `arb` CLI subcommands** instead of writing ad-hoc standalone scripts:

1. **Powered Multi-Generation Grounded RSI (`ai-research-bench powered-rsi`):**
   - Module: `src/bender_bench/workflow/powered_rsi_runner.py` (CLI: `ai-research-bench powered-rsi`).
   - Enforces `ParetoAnchorGate.strict_rsi_gate(min_samples_per_suite=50)` with **zero unvalidated fallbacks**, paired McNemar discordant telemetry (`ParetoAnchorGate.mcnemar_paired_check`), `NullSpaceProjector.deflate_null_projector` ($P_{g,\ell} = P_{g-1,\ell} - Q_{\text{orth}} Q_{\text{orth}}^\top$ across stacked generations), `WeightSurgeon._resolve_layers` (`backbone.layers` for `NemotronH`), and 3-layer coordinated bands (`params_touched` logged).
   - Canonical command:
     ```bash
     $MTPLX_VENV_BIN/ai-research-bench powered-rsi \
       --model checkpoints/base_nemotron_3.5_lightning \
       --report reports/RSI_NEMOTRON_POWERED_CAMPAIGN.json \
       --checkpoint-out checkpoints/nemotron_grounded_rsi_champion \
       --hours 4.0 --samples-per-suite 50 --max-candidates 64 --max-generations 8 --verify-samples 150
     ```
2. **Multi-Layer Additive Shared-Expert WSSC + Centered Router (`ai-research-bench moe-coresidency`):**
   - Modules: `src/bender_bench/cartridges/moe_multilayer.py` (`MoEMultiLayerCartridge`, `CenteredActivationRouter`, `AdditiveSharedExpertMount`, `compose_coresident_deltas`, `sha256_f32`) and `src/bender_bench/workflow/occamy_coresidency.py`.
   - Preserves base weights $W_0$ bit-exact via additive rank-$M$ shared-expert hooks + corpus-mean-centered prototype cosine routing (with `use_kernel=False` during `mlx-vlm` pure-MLX activation extraction on Qwen3.6 / Occamy), `sanitize_occamy_weights_and_fix_norm_shift`, thinking-aware balanced-brace `\boxed{}` extraction (`extract_math500_boxed_answer`), and `--math-max-tokens 2048` (`enable_thinking=False` default).
3. **Structural Null-Basis LoRA & Prefix-Stopped Upper-Band GSPO-Dr RLVR (`ai-research-bench rlvr-rsi`):**
   - Modules: `src/bender_bench/cartridges/composable_mount.py` (`NullBasisLoRALinear`, `ComposableAdditiveMount`, `RSICartridgeSlot`) and `src/bender_bench/workflow/rlvr_gspo_trainer.py`.
   - Parameterizes $\Delta W = \frac{\alpha}{r} B C V_{\text{null}}^\top$ with frozen orthonormal $V_{\text{null}}$, `MLX_DISABLE_COMPILE=1`, chunked checkpointed log-probs, DAPO `0 < k < G` dynamic filtering, `nemotron_h.group_expert_select` & `SwitchMLP`/`SwitchGLU` `stop_gradient(indices)` VJP patch, and `n=150` McNemar $p \le 0.05$ promotion gating.
   - Canonical command:
     ```bash
     $MTPLX_VENV_BIN/ai-research-bench rlvr-rsi \
       --model checkpoints/nemotron_grounded_rsi_champion \
       --report reports/RSI_NEMOTRON_RLVR_GSPO_CAMPAIGN.json \
       --checkpoint-out checkpoints/nemotron_grounded_rsi_rlvr \
       --steps 36 --group-size 8 --l-min 36 --rank 4 --alpha 8.0 --lr 1e-4 --verify-samples 150
     ```

