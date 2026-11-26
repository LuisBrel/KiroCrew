# Cross-Model Weight Grafting & Platonic Alignment Protocol

This reference documents the mathematics, implementation, and operational protocols for **Cross-Model Weight Grafting** (`src/bender_bench/surgery/cross_model_transfer.py` and `src/bender_bench/surgery/weight_merger.py`) in Bender-Bench.

---

## 1. The Core Vision: Transferring Smarter Weights Without Retraining

When a larger, smarter model (e.g. Qwen 2.5 27B, Nemotron-4 15B/340B, or DeepSeek-V3) has superior reasoning or coding skills, can we transfer its knowledge into a compact 4B local model (like Gemma-4-E4B-it) **without training on billions of tokens**?

Yes, through **Platonic Representation Alignment** (Balestriero & LeCun, 2024; Platonic Representation Hypothesis):
1. Independent neural networks trained on similar data converge toward isometric representation manifolds up to an orthogonal rotation.
2. Even when models have different hidden dimensions ($d_1 \ne d_2$), their core semantic subspaces can be aligned via **Rectangular Orthogonal Procrustes**.
3. Once aligned, donor weight deltas or expert feed-forward matrices can be grafted directly into the recipient model's plastic layers with nullspace protection.

---

## 2. Mathematical Formulation

### A. Orthogonal Procrustes Representation Alignment
Given donor activations $\mathbf{Z}_{\text{donor}} \in \mathbb{R}^{N \times d_{\text{donor}}}$ and recipient activations $\mathbf{Z}_{\text{recip}} \in \mathbb{R}^{N \times d_{\text{recip}}}$ on $N$ matched calibration prompts:

1. **Dimensional Matching**:
   If $d_{\text{donor}} \ne d_{\text{recip}}$, project or pad $\mathbf{Z}_{\text{donor}}$ onto $k = \min(d_{\text{donor}}, d_{\text{recip}})$ principal dimensions using SVD:
   $$\mathbf{Z}_{\text{donor}} = \mathbf{U}_D \mathbf{\Sigma}_D \mathbf{V}_D^T \implies \mathbf{\tilde{Z}}_{\text{donor}} = \mathbf{Z}_{\text{donor}} \mathbf{V}_{D, :k}$$

2. **Solving the Procrustes Problem**:
   Find the optimal orthogonal rotation matrix $\mathbf{R} \in \mathbb{R}^{d_{\text{donor}} \times d_{\text{recip}}}$ that minimizes representation divergence:
   $$\min_{\mathbf{R}^T \mathbf{R} = \mathbf{I}} \|\mathbf{Z}_{\text{donor}} \mathbf{R} - \mathbf{Z}_{\text{recip}}\|_F^2$$

   By the Kabsch-Umeyama theorem, compute SVD of the cross-covariance matrix $\mathbf{M} = \mathbf{Z}_{\text{donor}}^T \mathbf{Z}_{\text{recip}}$:
   $$\mathbf{M} = \mathbf{U} \mathbf{\Sigma} \mathbf{V}^T$$
   $$\mathbf{R} = \mathbf{U} \mathbf{V}^T$$
   Ensure proper orientation ($\det(\mathbf{R}) > 0$) by flipping the smallest singular vector if $\det(\mathbf{R}) = -1$.

3. **Grafting Donor Weights into Recipient Coordinates**:
   Given donor layer weight matrix $\mathbf{W}_{\text{donor}} \in \mathbb{R}^{d_{\text{donor}} \times d_{\text{ff}}}$:
   $$\mathbf{W}_{\text{aligned}} = \mathbf{R}^T \mathbf{W}_{\text{donor}}$$
   Then project through the recipient's nullspace shield:
   $$\Delta \mathbf{W}_{\text{safe}} = \alpha \cdot \mathbf{W}_{\text{aligned}} \cdot \mathbf{P}_{\text{null}}$$

---

## 3. Merging Protocols: TIES, DARE & SLERP

When combining multiple donor patches or merging candidate weights from different RSI runs:

### 1. TIES-Merging (Trimming, Elect Sign, Disjoint Merge)
- **Trim**: Keep only the top-$p\%$ largest magnitude parameters in $\Delta \mathbf{W}$ ($p \approx 20\%$), zero out the rest.
- **Elect Sign**: Compute dominant consensus sign across all models:
  $$\mathbf{S} = \text{sgn}\left(\sum_{m=1}^M w_m \text{Trim}(\Delta \mathbf{W}_m)\right)$$
- **Disjoint Merge**: Retain only elements where $\text{sgn}(\Delta \mathbf{W}_m) = \mathbf{S}$, and average surviving values.

### 2. DARE-TIES (Drop And REscale)
- Randomly drop parameter deltas with probability $p \in [0.2, 0.7]$ using a Bernoulli mask.
- Rescale remaining deltas by $\frac{1}{1 - p}$ to preserve mathematical expectation $\mathbb{E}[\Delta \mathbf{W}_{\text{DARE}}] = \Delta \mathbf{W}$.
- Apply TIES sign election on rescaled deltas. This drastically reduces multi-task parameter interference.

### 3. Orthogonal Subspace Stacking
When two donor patches $\Delta \mathbf{W}_1$ and $\Delta \mathbf{W}_2$ target the same module:
1. Compute SVD of $\Delta \mathbf{W}_1 = \mathbf{U}_1 \mathbf{\Sigma}_1 \mathbf{V}_1^T$.
2. Project $\Delta \mathbf{W}_2$ onto the nullspace of $\mathbf{V}_1$:
   $$\mathbf{P}_1^{\perp} = \mathbf{I} - \mathbf{V}_1 \mathbf{V}_1^T$$
   $$\Delta \mathbf{W}_2^{\perp} = \Delta \mathbf{W}_2 \cdot \mathbf{P}_1^{\perp}$$
3. Fused weight: $\mathbf{W}_{\text{fused}} = \mathbf{W}_0 + \Delta \mathbf{W}_1 + \Delta \mathbf{W}_2^{\perp}$.
4. Verifies orthogonality: $\|\Delta \mathbf{W}_2^{\perp} \mathbf{V}_1\|_F \approx 0$. Both skills coexist without crosstalk!

---

## 4. How to Run Cross-Model Grafting in Bender-Bench

### Step 1: Extract and Align Representations
```python
import mlx.core as mx
from bender_bench.surgery.cross_model_transfer import CrossModelTransferEngine

engine = CrossModelTransferEngine(
    recipient_model_path="$MODELS_DIR/gemma-4-e4b-it-4bit",
    donor_model_path="Qwen/Qwen2.5-7B-Instruct"  # or Nemotron-4-15B
)

# Compute alignment rotation matrix R from calibration prompts
alignment_matrix = engine.compute_procrustes_alignment(
    donor_layer=14,
    recipient_layer=20,
    calibration_prompts=["Solve for x in 3x + 12 = 45", "Write a binary search in Python"]
)
```

### Step 2: Graft Expert Down-Projection into Intermediate Plastic Region
```python
# Graft donor expert subspace with Nullspace protection
grafted_twin = engine.graft_layer_subspace(
    donor_layer=14,
    recipient_layer=20,
    module_name="mlp.down_proj",
    alignment_matrix=alignment_matrix,
    alpha=0.00005,
    use_nullspace=True,
    rank_preserved=16
)
```

### Step 3: Verify Against Pareto Anchor Gate
```python
from bender_bench.eval.pareto_gate import ParetoAnchorGate
from bender_bench.eval.ground_truth_evaluator import GroundTruthEvaluator

gate = ParetoAnchorGate()
# Evaluates target leap and verifies 0.0% regression on ARC, IFEval, HumanEval
decision = gate.evaluate_candidate(target_suite="math500", baseline_scores=..., candidate_scores=...)
if decision.passed:
    grafted_twin.save_physical_checkpoint("checkpoints/gemma4_qwen_math_graft")
```

---

## 5. Gen 11 128-Neuron Sinkhorn Entropic Optimal Transport Grafter (`bender graft`)

When grafting capability across models with divergent internal neuron orderings, hard 1-to-1 matching causes semantic misalignment. The Gen 11 Sinkhorn Grafter solves this by mapping donor neurons to recipient neurons via entropic optimal transport:

```bash
# Execute 128-neuron cross-layer or cross-model graft via CLI
bender graft \
  --donor checkpoints/jimmy_zero_regression_champion \
  --recipient checkpoints/jimmy_zero_regression_champion \
  --donor-layer 20 \
  --recipient-layer 18 \
  --k 128 \
  --alpha 0.10 \
  --sinkhorn-reg 0.05
```

### Mathematical Pipeline:
1. **Top-$K$ Neuron Selection**: Extract $K=128$ donor neurons with highest $L_2$ activation magnitude and target benchmark alignment.
2. **Pairwise Dissimilarity Cost Matrix**:
   $$C_{ij} = 1 - \frac{\mathbf{u}_i \cdot \mathbf{v}_j}{\|\mathbf{u}_i\|_2 \|\mathbf{v}_j\|_2} \in [0, 2]$$
3. **Sinkhorn Entropic Solver**: Solve $\min_T \langle C, T \rangle + \epsilon H(T)$ such that $T \mathbf{1} = \frac{1}{K}\mathbf{1}$ and $T^T \mathbf{1} = \frac{1}{K}\mathbf{1}$:
   $$T = \text{diag}(\mathbf{a}) \exp(-C / \epsilon) \text{diag}(\mathbf{b})$$
   Run until marginal constraint $\|T \mathbf{1} - \mathbf{p}\|_\infty < 10^{-4}$ (typically 20–50 iterations).
4. **Targeted Row Injection**:
   Only the target indices $J \subset \{1 \dots d_{\text{model}}\}$ are updated:
   $$W_{\text{recipient}}[J, :] \leftarrow (1 - \alpha) W_{\text{recipient}}[J, :] + \alpha \, (K \cdot T \cdot W_{\text{donor}}[I, :] \cdot R_{\text{platonic}})$$
   The remaining $d_{\text{model}} - K$ rows (e.g. 2,432 out of 2,560 rows) remain 100% untouched.
5. **Zero-Regression Guarantee**: Projected onto $P_{\text{null}}$ and quantized via the Grid-Anchored Quantizer, verifying 0.0% regression across GSM-Symbolic, LiveCodeBench, and anchor benchmarks.

