# 8-Dimensional Cartography, Audit Ledger Schema & RSI Protocol

This reference defines the exact data schemas and verification contracts for **Bender-Bench**.

---

## 1. The 8-Dimensional Neural Cartography Output Schema (`L0`–`L7`)

When `bender scan <model>` runs, it produces a structured JSON/Markdown report under `<8,000 tokens`:

| Level | Module | Key Metrics Returned |
| :--- | :--- | :--- |
| **`L0`** | `l0_spectral_atlas.py` | Per-matrix `shape`, `dtype`, `is_quantized`, `frobenius_norm`, `spectral_norm` ($\sigma_1$), `effective_rank`, `condition_number` ($\sigma_1/\sigma_{\min}$), `powerlaw_alpha` ($\alpha$), `rank1_dominance` ($\sigma_1^2 / \|W\|_F^2$). |
| **`L1`** | `l1_circuit_topology.py` | GQA-aware `qk_induction_scores`, `ov_copy_suppression_scores`, `weight_logit_lens_top_tokens` (top 8 promoted/suppressed vocab tokens per layer's principal singular vectors). |
| **`L2`** | `l2_dependency_graph.py` | Cross-layer subspace coupling $\mathcal{I}(A_l \rightarrow B_{l'})$ showing which downstream attention heads and MLP gates read from any upstream writer subspace. |
| **`L3`** | `l3_fragility_map.py` | Per-layer and per-column-block classification into 🔴 **Zone Red** (top 5% Wanda/Fisher sensitivity, locked), 🟡 **Zone Yellow** (requires $P_{\text{null}}$), and 🟢 **Zone Green** (plastic/dormant, safe for direct surgery or guardrail gates). |
| **`L4`** | `l4_knowledge_index.py` | Fact-memory capacity index vs. procedural routing index across layers. |
| **`L5`** | `l5_contrastive_probe.py` | Causal difference vector $\mathbf{u} \in \mathbb{R}^{d_{\text{model}}}$, top-64 writer neuron indices, attention head shift matrix (e.g., Head 10.2 honest vs. sycophant attention mass), and Teacher-Forced Branch LogP differentials. |
| **`L6`** | `l6_polysemantic_demix.py` | Superposition score (multi-domain activation overlap) and local sparse basis de-mixing matrix. |
| **`L7`** | `l7_platonic_scanner.py` | Per-layer Theorem 2 Davis-Kahan kernel mismatch bound against a reference Teacher model. |

---

## 2. `.wsp` Weight-Space Patch & Manifest Specification

Modeled on and extending `RikiyaT/lm_understand-logs/exp8_math/runs/p50c/work_notes/frozen_weights_manifest.json`:

Every `.wsp` patch directory (`patches/<patch_id>/`) contains:
1. `manifest.json`:
```json
{
  "patch_id": "wsp_20261103_qwen35_math_loop_fix",
  "base_model": "Qwen/Qwen3.5-0.8B",
  "created_at": "2026-11-03T02:50:00+01:00",
  "operation_type": "sparse_directional_edit",
  "hypothesis": "Subtract unit repetition direction u (alpha=6.0) from top 64 writer columns in layers 15 and 19 MLP down_proj",
  "total_model_params": 800000000,
  "total_changed_values": 131072,
  "modified_ratio": 0.00016384,
  "tensors": {
    "model.language_model.layers.15.mlp.down_proj.weight": {
      "base_sha256": "9237d35fc861bd0d02170e46300cb887f2a5b448044fbed92013fbe9060228cd",
      "edited_sha256": "...",
      "shape": [1024, 3584],
      "selected_neurons": [0, 2, 11, 25, "..."],
      "alpha": 6.0,
      "nullspace_projected": true,
      "l3_zone_touched": "GREEN_YELLOW",
      "changed_values": 65536,
      "relative_frobenius_change": 0.106357
    }
  },
  "verification": {
    "anchor_kl_divergence": 0.0082,
    "perplexity_drift_pct": 0.14,
    "branch_logp_bad_delta": -0.1031,
    "branch_logp_prod_delta": -0.0090,
    "holdout_accuracy_before": 0.1059,
    "holdout_accuracy_after": 0.6042,
    "passed_all_gates": true
  }
}
```
2. `delta.npz` or `delta.safetensors`: Stores only the sparse modified columns or low-rank factors $(\mathbf{u}, \mathbf{v}, \text{selected\_neurons})$ for `<1 MB` storage.

---

## 3. Immutable Flight Recorder Schema (`SQLite` + `JSONL`)

Stored at `$BENDER_BENCH_ROOT/ledger/`:
* `flight_recorder.db` (SQLite3 with WAL mode enabled for zero-dependency reliability, plus optional DuckDB analytical export):
  * `experiments` (`exp_id`, `model_id`, `goal`, `started_at`, `status`, `best_patch_id`)
  * `turns` (`turn_id`, `exp_id`, `step_num`, `hypothesis`, `tool_or_code`, `cartography_summary`, `duration_sec`)
  * `patches` (`patch_id`, `exp_id`, `turn_id`, `manifest_json`, `kl_drift`, `primary_metric_before`, `primary_metric_after`, `promoted`)
  * `playbook_rules` (`rule_id`, `symptom_signature`, `l0_l7_pattern`, `recommended_operator`, `historical_win_rate`, `avg_metric_gain`)
* `trajectories.jsonl`: Append-only stream of every event, reasoning trace, and evaluation scorecard.

---

## 4. The 4-Gate Shadow Twin RSI Promotion Contract

When an Architect model edits a candidate checkpoint ($M_{\text{candidate}}$) in Unified Memory:
1. **Gate 1 (Structural & Zone Safety)**: Zero edits to `embed_tokens`, `lm_head`, final `RMSNorm`, or locked `L3` Zone-Red columns.
2. **Gate 2 (Anchor Invariance)**: Anchor KL-divergence $D_{\text{KL}}(P_{\text{base}} \| P_{\text{cand}}) \le 0.03$ and perplexity drift $\le 1.5\%$.
3. **Gate 3 (Statistical Target Gain & Canary Pass)**: Target holdout gain $\Delta \text{Acc} \ge 2 \cdot \text{SE}$ AND $100\%$ pass rate on the sealed `canary_vault` tests.
4. **Gate 4 (Meta-Skill Non-Regression)**: Candidate model scores $\ge$ Base model on the `wsp_benchmark` tasks.
Only when all 4 gates pass is $M_{\text{candidate}}$ promoted to the active baseline.
