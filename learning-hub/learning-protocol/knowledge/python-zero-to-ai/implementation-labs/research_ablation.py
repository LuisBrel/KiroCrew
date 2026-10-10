"""A preregistered synthetic ablation with paired seeds and held-out evaluation.
Run: python research_ablation.py
Original experiment, not evidence of state-of-the-art or real-world performance.
"""

from __future__ import annotations
import hashlib
import itertools
import json
import numpy as np

PLAN = {
    "question": "Does the second informative feature lower held-out squared error?",
    "seeds": list(range(8)),
    "alphas": [0.0, 0.1, 1.0],
    "train": 32,
    "validation": 32,
    "test": 128,
    "metric": "mean squared error",
    "direction": "baseline minus augmented; positive favors augmented",
    "selection": "validation only; one final test evaluation per selected model",
    "interval": "percentile bootstrap of paired seed differences; seed variation only",
}


def fit(x, y, alpha):
    regularizer = np.eye(x.shape[1]) * alpha
    regularizer[-1, -1] = 0
    return np.linalg.solve(x.T @ x + regularizer, x.T @ y)


def experiment(seed):
    rng = np.random.default_rng(seed)
    x = rng.normal(size=(192, 2))
    y = 2 * x[:, 0] + 0.8 * x[:, 1] + rng.normal(0, 0.3, 192)
    # Independent rows; disjoint indices are fixed before any fit or selection.
    train = np.arange(32)
    validation = np.arange(32, 64)
    test = np.arange(64, 192)
    results = {}
    for name, columns in [("baseline", [0]), ("augmented", [0, 1])]:
        design = np.c_[x[:, columns], np.ones(len(x))]
        candidates = []
        for alpha in PLAN["alphas"]:
            w = fit(design[train], y[train], alpha)
            validation_error = float(
                np.mean((design[validation] @ w - y[validation]) ** 2)
            )
            candidates.append((validation_error, alpha, w))
        _, alpha, w = min(candidates, key=lambda c: (c[0], c[1]))
        error = float(np.mean((design[test] @ w - y[test]) ** 2))
        results[name] = {
            "chosen_alpha": alpha,
            "test_mse": error,
            "validation_trials": [
                {"mse": v, "alpha": a} for v, a, _ in candidates
            ],
        }
    return {
        "seed": seed,
        "results": results,
        "difference": results["baseline"]["test_mse"]
        - results["augmented"]["test_mse"],
    }


def uncertainty(differences, seed=71):
    d = np.asarray(differences, dtype=float)
    if d.ndim != 1 or not 2 <= len(d) <= 16 or not np.isfinite(d).all():
        raise ValueError("Use 2–16 finite paired differences")
    rng = np.random.default_rng(seed)
    means = d[rng.integers(len(d), size=(4000, len(d)))].mean(axis=1)
    low, high = np.quantile(means, [0.025, 0.975])
    # This sign-flip calculation needs symmetric exchangeability under its null.
    observed = abs(float(d.mean()))
    null = [
        abs(float(np.mean(d * np.asarray(signs))))
        for signs in itertools.product((-1, 1), repeat=len(d))
    ]
    p = sum(value >= observed - 1e-14 for value in null) / len(null)
    return {
        "mean_difference": float(d.mean()),
        "bootstrap_95": [float(low), float(high)],
        "two_sided_signflip_p": p,
        "null_assumption": "Paired differences are sign-exchangeable under the null.",
    }


def demo():
    runs = [experiment(seed) for seed in PLAN["seeds"]]
    assert runs == [experiment(seed) for seed in PLAN["seeds"]]
    values = [r["difference"] for r in runs]
    report = uncertainty(values)
    assert (
        report["mean_difference"] > 0.1
    )  # This known synthetic task, not a general law.
    assert uncertainty([0.0] * 8)["two_sided_signflip_p"] == 1.0
    return {
        "plan": PLAN,
        "plan_sha256": hashlib.sha256(
            json.dumps(PLAN, sort_keys=True).encode()
        ).hexdigest(),
        "all_runs": runs,
        "analysis": report,
        "repeatability": True,
        "limits": "Eight synthetic training/test datasets, not eight human cohorts. The interval covers this seed experiment, not unknown domain shift. No future seed was selected or suppressed.",
    }


if __name__ == "__main__":
    print(json.dumps(demo(), indent=2))
