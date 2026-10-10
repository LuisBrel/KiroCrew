"""A complete NumPy MLP: forward pass, loss, manual backprop, fit and evaluation.

The synthetic two-dimensional XOR-like task demonstrates nonlinear learning.
This is original teaching code, not a benchmark or production classifier.
Run: python manual_mlp.py
"""

from __future__ import annotations
import json
import numpy as np


def initialize(seed=7, width=8):
    rng = np.random.default_rng(seed)
    return {
        "w1": rng.normal(0, 0.4, (2, width)),
        "b1": np.zeros(width),
        "w2": rng.normal(0, 0.4, (width, 1)),
        "b2": np.zeros(1),
    }


def forward(p, x):
    x = np.asarray(x, dtype=float)
    if x.ndim != 2 or x.shape[1] != 2 or not np.isfinite(x).all():
        raise ValueError("Expected finite (batch,2) input")
    h = np.tanh(x @ p["w1"] + p["b1"])
    logits = h @ p["w2"] + p["b2"]
    probability = np.exp(-np.logaddexp(0, -logits))
    return h, logits, probability


def loss_grad(p, x, y):
    h, z, prob = forward(p, x)
    y = np.asarray(y, dtype=float)
    if y.shape != z.shape or not np.isin(y, [0, 1]).all() or len(y) == 0:
        raise ValueError("Expected one binary target per input row")
    loss = float(np.mean(np.logaddexp(0, z) - y * z))
    dz = (prob - y) / len(y)
    g = {"w2": h.T @ dz, "b2": dz.sum(axis=0)}
    dh = (dz @ p["w2"].T) * (1 - h * h)
    g.update(w1=x.T @ dh, b1=dh.sum(axis=0))
    return loss, g


def dataset(rng, count):
    centers = np.array([[-1, -1], [-1, 1], [1, -1], [1, 1]], dtype=float)
    labels = np.array([[0], [1], [1], [0]], dtype=float)
    indices = rng.integers(4, size=count)
    return centers[indices] + rng.normal(0, 0.12, (count, 2)), labels[
        indices
    ]


def gradient_check(p, x, y):
    _, g = loss_grad(p, x, y)
    worst = 0.0
    for name, value in p.items():
        for index in list(np.ndindex(value.shape))[:4]:
            old = value[index]
            epsilon = 1e-5
            try:
                value[index] = old + epsilon
                plus, _ = loss_grad(p, x, y)
                value[index] = old - epsilon
                minus, _ = loss_grad(p, x, y)
            finally:
                value[index] = old
            worst = max(
                worst, abs((plus - minus) / (2 * epsilon) - g[name][index])
            )
    return float(worst)


def demo(steps=800):
    if not 1 <= steps <= 5000:
        raise ValueError("Unsupported step budget")
    rng = np.random.default_rng(17)
    x, y = dataset(rng, 128)
    vx, vy = dataset(rng, 64)
    p = initialize()
    initial, _ = loss_grad(p, x, y)
    error = gradient_check(p, x[:5], y[:5])
    for _ in range(steps):
        _, g = loss_grad(p, x, y)
        for name in p:
            p[name] -= 0.1 * g[name]
    final, _ = loss_grad(p, x, y)
    validation, _ = loss_grad(p, vx, vy)
    restored = {
        k: np.array(v)
        for k, v in json.loads(
            json.dumps({k: v.tolist() for k, v in p.items()})
        ).items()
    }
    np.testing.assert_array_equal(
        forward(p, vx)[2], forward(restored, vx)[2]
    )
    accuracy = float(np.mean((forward(p, vx)[2] >= 0.5) == vy))
    return {
        "scope": "Synthetic nonlinear-classification exercise only",
        "initial_loss": initial,
        "training_loss": final,
        "held_out_loss": validation,
        "held_out_accuracy": accuracy,
        "gradient_max_abs_error": error,
        "checkpoint_prediction_parity": True,
    }


if __name__ == "__main__":
    print(json.dumps(demo(), indent=2))
