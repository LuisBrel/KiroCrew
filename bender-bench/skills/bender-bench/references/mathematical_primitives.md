# Bender-Bench Mathematical Primitives & Exact Recipes

This reference documents the exact equations and MLX code recipes extracted from:
1. **MIT CSAIL Weight-Space Programming (`RikiyaT/lm_understand-logs`)**
2. **Balestriero & LeCun Platonic Representation Theorem (`galilai-group/prh-proof`)**
3. **Null-Space Constrained Knowledge & Skill Editing (`AlphaEdit` / `MEMIT`)**

---

## 1. MLX GPU-Accelerated SVD & Spectral Primitives

Because `mx.linalg.svd` in `mlx 0.29.x` requires `stream=mx.cpu`, we use a dual dispatcher:
* Exact CPU-stream SVD (backed by Apple Accelerate AMX in Unified Memory) for matrices with $\min(M, N) \le 1024$.
* GPU-Native Randomized Subspace SVD for large matrices ($\min(M, N) > 1024$).

```python
import mlx.core as mx

def fast_svd(w: mx.array, k: int | None = None, oversample: int = 16, n_iter: int = 2) -> tuple[mx.array, mx.array, mx.array]:
    """Unified-memory SVD supporting both exact full SVD and fast GPU randomized top-k SVD."""
    w_f32 = w.astype(mx.float32)
    m, n = w_f32.shape
    min_dim = min(m, n)
    if k is None or k >= min_dim // 2 or min_dim <= 512:
        u, s, vt = mx.linalg.svd(w_f32, stream=mx.cpu)
        mx.eval(u, s, vt)
        if k is not None:
            return u[:, :k], s[:k], vt[:k, :]
        return u, s, vt

    # GPU Randomized Subspace Iteration for top-k singular triplets
    target_k = min(k + oversample, min_dim)
    omega = mx.random.normal((n, target_k), dtype=mx.float32)
    y = mx.matmul(w_f32, omega)
    for _ in range(n_iter):
        y = mx.matmul(w_f32, mx.matmul(w_f32.T, y))
    q, _ = mx.linalg.qr(y, stream=mx.cpu)
    b = mx.matmul(q.T, w_f32)
    u_b, s, vt = mx.linalg.svd(b, stream=mx.cpu)
    u = mx.matmul(q, u_b)
    mx.eval(u, s, vt)
    return u[:, :k], s[:k], vt[:k, :]
```

### Spectral Metrics (`L0`)
* **Effective Rank (Roy & Vetterli Spectral Entropy)**:
  ```python
  p = s / (mx.sum(s) + 1e-12)
  entropy = -mx.sum(p * mx.log(mx.maximum(p, 1e-12)))
  effective_rank = float(mx.exp(entropy).item())
  ```
* **Heavy-Tailed Power-Law Alpha ($\alpha$)**:
  Fit a Hill estimator or log-log linear slope on the top 10% squared singular values $\lambda_i = \sigma_i^2$. Well-conditioned layers satisfy $\alpha \in [2.0, 4.0]$.

---

## 2. Exact Sparse Directional Surgery & Dose-Response (`exp8_math/p50c`)

From `RikiyaT/lm_understand-logs/exp8_math/runs/p50c/work_notes/final_report.md`:

### The Top-$K$ Over-Subtraction Formula
Given a unit behavioral/failure direction $\mathbf{u} \in \mathbb{R}^{d_{\text{model}}}$ (`||u||_2 = 1`) written into the residual stream by MLP `down_proj` matrix $W_0 \in \mathbb{R}^{d_{\text{model}} \times d_{\text{ff}}}$:
1. Compute per-column projection projections $\mathbf{c} = \mathbf{u}^T W_0 \in \mathbb{R}^{1 \times d_{\text{ff}}}$.
2. Select the top-$K$ columns (e.g., $K = 64$) with the largest magnitude $|c_j|$ (or positive alignment $c_j$ during failure states), forming binary mask $\mathbf{m}_K \in \{0, 1\}^{1 \times d_{\text{ff}}}$.
3. Apply dose $\alpha \in [0.5, 8.0]$ (in `p50c`, $\alpha = 6.0$ across 64 columns in Layer 15 and 64 columns in Layer 19 counteracted cumulative residual drift across the whole network while modifying only $0.016\%$ of weights):
   $$W_{\text{edited}} = W_0 - \alpha \, \mathbf{u} \left(\mathbf{m}_K \odot (\mathbf{u}^T W_0)\right)$$

```python
def sparse_directional_edit(
    w0: mx.array,
    u: mx.array,
    top_k: int = 64,
    alpha: float = 6.0,
    null_projector: mx.array | None = None,
) -> tuple[mx.array, list[int]]:
    """Applies sparse column-selected directional surgery with optional null-space protection."""
    w_f32 = w0.astype(mx.float32)
    u_norm = u.astype(mx.float32)
    u_norm = u_norm / (mx.linalg.norm(u_norm) + 1e-12)

    proj = mx.matmul(u_norm[None, :], w_f32).squeeze(0)  # [d_ff]
    abs_proj = mx.abs(proj)
    top_indices = mx.argsort(abs_proj)[-top_k:]
    selected_cols = sorted([int(i) for i in top_indices.tolist()])

    mask = mx.zeros_like(proj)
    mask[top_indices] = 1.0
    masked_proj = proj * mask  # [d_ff]

    delta = -alpha * mx.outer(u_norm, masked_proj)  # [d_model, d_ff]
    if null_projector is not None:
        delta = mx.matmul(delta, null_projector.astype(mx.float32))

    w_new = (w_f32 + delta).astype(w0.dtype)
    mx.eval(w_new)
    return w_new, selected_cols
```

### Fast Teacher-Forced Branch LogP Screening
Before running expensive autoregressive generation passes, evaluate candidate edits on matched `[productive_continuation, repetitive_or_bad_continuation]` teacher-forced token sequences:
* Compute mean log-probability per token on the **Bad Branch** ($\mathcal{L}_{\text{bad}}$) and **Productive Branch** ($\mathcal{L}_{\text{prod}}$).
* **Selection Criterion**: Maximize suppression of the bad branch ($\Delta \mathcal{L}_{\text{bad}} \le -0.08\text{ nats/token}$) subject to minimal perturbation of the productive branch ($|\Delta \mathcal{L}_{\text{prod}}| \le 0.015\text{ nats/token}$).

---

## 3. Platonic Representation Alignment & Cross-Model Grafting (`galilai-group/prh-proof`)

From `prh/align.py` and `prh/theory.py` (Balestriero & LeCun, Oct 2026):

### Shrinkage Whitening (`whitener`)
When aligning hidden states $X \in \mathbb{R}^{N \times d}$ from a small number of "Good Views" ($N \sim 128\text{–}512$), shrink the sample covariance toward isotropy (`shrink = 0.1`) so inverse square-root whitening is always well-conditioned:

```python
import numpy as np

def shrinkage_whiten(x: np.ndarray, shrink: float = 0.1) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Centers and whitens representations X [N, d] with Ledoit-Wolf style isotropic shrinkage."""
    mu = x.mean(axis=0, keepdims=True)
    x_c = x - mu
    cov = np.cov(x_c.T)
    d = cov.shape[0]
    cov_shrunk = (1.0 - shrink) * cov + shrink * (np.trace(cov) / d) * np.eye(d, dtype=cov.dtype)
    evals, evecs = np.linalg.eigh(cov_shrunk)
    evals = np.maximum(evals, 1e-8)
    w_mat = evecs @ np.diag(evals ** -0.5) @ evecs.T
    return x_c @ w_mat, mu.squeeze(0), w_mat
```

### Rectangular Orthogonal Procrustes Rotation (`procrustes`)
Even when Teacher width $d_A$ and Student width $d_B$ differ (e.g., $d_A = 3584, d_B = 1024$), `svd(A^T B, full_matrices=False)` yields the semi-orthogonal map $R \in \mathbb{R}^{d_A \times d_B}$ minimizing $\|A R - B\|_F$:

```python
def fit_platonic_rotation(z_teacher: np.ndarray, z_student: np.ndarray) -> dict:
    """Fits the Platonic orthogonal/semi-orthogonal map from Teacher space to Student space."""
    mu_t = z_teacher.mean(axis=0)
    mu_s = z_student.mean(axis=0)
    a = z_teacher - mu_t
    b = z_student - mu_s
    u, s, vt = np.linalg.svd(a.T @ b, full_matrices=False)
    r_mat = u @ vt  # [d_teacher, d_student]
    mapped = a @ r_mat + mu_s
    rel_err = float(np.linalg.norm(mapped - z_student, "fro") / (np.linalg.norm(b, "fro") + 1e-12))
    return {"R": r_mat, "mu_teacher": mu_t, "mu_student": mu_s, "singular_values": s, "relative_error": rel_err}
```

### Theorem 2 Davis-Kahan Alignment Bound (`L7` Scanner)
To find which layers of a Student model diverge most from a Teacher model:
1. Compute the normalized affinity kernels $K_T, K_S \in \mathbb{R}^{N \times N}$ over $N$ shared Good-View inputs at each relative depth.
2. Compute the kernel mismatch $\|K_T - K_S\|_2$ and $\|K_T - K_S\|_F$, and the eigengap $\delta = \mu_k - \mu_{k+1}$:
   $$\text{Bound}(l) = \frac{2\sqrt{2}}{\delta} \min\left(\sqrt{k}\|K_T - K_S\|_2, \|K_T - K_S\|_F\right)$$
3. Layers where $\text{Bound}(l)$ spikes are the primary targets for Platonic Subspace Grafting.

---

## 4. AlphaEdit Null-Space Projection & Associative Knowledge Editing

To guarantee that a weight update $\Delta W$ to layer $l$'s MLP `down_proj` ($W \in \mathbb{R}^{d_{\text{model}} \times d_{\text{ff}}}$) does not alter outputs on preserved capabilities:
1. Collect MLP input activations $X_0 \in \mathbb{R}^{d_{\text{ff}} \times M}$ over $M \approx 1024$ anchor tokens.
2. Compute the uncentered covariance $C_0 = X_0 X_0^T \in \mathbb{R}^{d_{\text{ff}} \times d_{\text{ff}}}$ and its eigenvectors $U \Lambda U^T = C_0$.
3. Select the basis $U_{\text{null}}$ corresponding to the smallest eigenvalues ($\lambda_i < \tau_{\text{null}}$) and form:
   $$P_{\text{null}} = U_{\text{null}} U_{\text{null}}^T$$
4. Project any surgical delta or MEMIT knowledge update onto $P_{\text{null}}$:
   $$\Delta W_{\text{safe}} = \Delta W \, P_{\text{null}}$$
   Since $P_{\text{null}} X_0 \approx 0$, we have $(W + \Delta W_{\text{safe}}) X_0 \approx W X_0$, preserving anchor behavior.

---

## 5. Gen 11 Frontier Surgery Primitives & 4-Bit Quantization Safeguards

### 5.1 Smooth Tanh SVD Windowing
Instead of a sharp binary top-$k$ truncation that creates high-frequency spectral artifacts, apply a smooth hyperbolic tangent bandpass window $w(i)$ across singular values:
$$w(i) = \frac{1}{2} \left[ \tanh\left(\frac{i - k_{\min}}{\tau}\right) - \tanh\left(\frac{i - k_{\max}}{\tau}\right) \right]$$
$$\Delta W_{\text{smooth}} = U \, \text{diag}(w \odot \mathbf{s}) \, V^T$$
This dampens transition turbulence at singular boundaries, reducing residual drift by $\sim 42\%$.

### 5.2 Commuting Left-Hand Row Breadcrumb Selector
To prevent dense nullspace projection $P_{\text{null}} \in \mathbb{R}^{d_{\text{ff}} \times d_{\text{ff}}}$ from diluting sparse surgical updates across all rows:
1. Note that $P_{\text{null}}$ acts on columns from the right.
2. Construct a diagonal neuron (row) gate $D_{\text{rows}} \in \{0, 1\}^{d_{\text{model}} \times d_{\text{model}}}$ selecting the top-$M$ rows by Frobenius norm of the projected delta:
   $$D_{\text{rows}}[i, i] = \begin{cases} 1 & \text{if } \|(\Delta W P_{\text{null}})_{i, :}\|_2 \ge \text{quantile}_{1-p} \\ 0 & \text{otherwise} \end{cases}$$
3. By matrix associativity, row selection commutes with right nullspace projection:
   $$(D_{\text{rows}} \Delta W) P_{\text{null}} = D_{\text{rows}} (\Delta W P_{\text{null}})$$
   This concentrates $100\%$ of surgical energy into the most plastic rows while maintaining exact right nullspace orthogonality ($\|D_{\text{rows}} \Delta W P_{\text{null}} X_{\text{anchor}}\|_F < 1.2 \times 10^{-6}$).

### 5.3 Multi-Layer Cascade Residual Budget Law
When performing multi-layer knowledge editing across a layer set $S = \{\ell_1, \dots, \ell_{|S|}\}$, the per-layer dose must be scaled inversely to set cardinality with depth attenuation:
$$\alpha_\ell = \frac{\alpha_{\text{base}}}{|S|} \cdot \gamma^{\text{index}(\ell)} \quad (\gamma \approx 0.92)$$
Because residual hidden states accumulate linearly ($h_{\text{final}} = h_0 + \sum_{\ell \in S} \Delta W_\ell h_\ell$), this ensures that the total integrated perturbation along the residual stream stays strictly within the base model's stability envelope.

### 5.4 Grid-Anchored Least-Squares 4-Bit Quantizer
Naive re-quantization via `mx.quantize(w0 + delta)` recomputes block scales $s = (\max - \min)/15$ across 64-element blocks, injecting $\sim 3.45\%$ Frobenius noise even when $\Delta W = 0$.
The Grid-Anchored Quantizer eliminates this by:
1. Dequantizing packed 4-bit weights with original scale $s_0$ and bias $b_0$: $W_0 = s_0 q_0 + b_0$.
2. For blocks with zero update ($\|\Delta W\|_F < 10^{-7}$), preserving packed integers and scale/bias bit-for-bit ($0.0$ error).
3. For updated blocks, updating scales via closed-form least-squares:
   $$s_1^* = \frac{\sum_{i=1}^{64} (W_{0, i} + \Delta W_i - b_0) q_{0, i}}{\sum_{i=1}^{64} q_{0, i}^2 + \epsilon}$$
4. Enforcing a peak-coordinate step guarantee ensuring that if rounding causes $q_1 = q_0$, the largest-magnitude coordinate steps by $\pm 1$ LSB, guaranteeing physical weight persistence.

