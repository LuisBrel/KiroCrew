"""Real two-process data-parallel gradient aggregation with uneven shards.
Run: python distributed_gradient.py
This CPU teaching program is not torch DDP, a cluster or a speed benchmark.
"""

from __future__ import annotations
from concurrent.futures import ProcessPoolExecutor
import hashlib
import json
import multiprocessing as mp
import numpy as np


def fingerprint(weights):
    return hashlib.sha256(
        np.asarray(weights, dtype="<f8").tobytes()
    ).hexdigest()


def shard_gradient(task):
    identifier, x, y, weights, version = task
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    weights = np.asarray(weights, dtype=float)
    if (
        x.ndim != 2
        or len(x) == 0
        or y.shape != (len(x),)
        or weights.shape != (x.shape[1],)
    ):
        raise ValueError("Invalid shard shape")
    if not all(np.isfinite(a).all() for a in (x, y, weights)):
        raise ValueError("Nonfinite shard")
    residual = x @ weights - y
    return {
        "id": identifier,
        "count": len(x),
        "version": version,
        "weights_sha256": fingerprint(weights),
        "gradient_sum": 2 * x.T @ residual,
        "squared_error_sum": float(residual @ residual),
    }


def reduce_gradients(results, *, expected_ids, weights, version):
    weights = np.asarray(weights, dtype=float)
    if weights.ndim != 1 or not weights.size or not np.isfinite(weights).all():
        raise ValueError("Supply a finite nonempty parameter vector")
    if not expected_ids or len(set(expected_ids)) != len(expected_ids):
        raise ValueError("Expected shard IDs must be nonempty and unique")
    if len(results) != len(expected_ids) or {
        r["id"] for r in results
    } != set(expected_ids):
        raise ValueError("Missing, extra or duplicate shard result")
    total = 0
    gradient = np.zeros_like(weights, dtype=float)
    loss_sum = 0.0
    for result in results:
        if result["version"] != version or result[
            "weights_sha256"
        ] != fingerprint(weights):
            raise ValueError("Stale model replica")
        count = result["count"]
        g = np.asarray(result["gradient_sum"], dtype=float)
        if (
            type(count) is not int
            or count <= 0
            or g.shape != weights.shape
            or not np.isfinite(g).all()
        ):
            raise ValueError("Invalid gradient/count")
        if (not np.isfinite(result["squared_error_sum"])
                or result["squared_error_sum"] < 0):
            raise ValueError("Invalid squared-error sum")
        total += count
        gradient += g
        loss_sum += result["squared_error_sum"]
    if not np.isfinite(gradient).all() or not np.isfinite(loss_sum):
        raise ValueError("Aggregated result overflowed")
    return gradient / total, loss_sum / total


def demo():
    rng = np.random.default_rng(37)
    x = np.c_[rng.normal(size=33), np.ones(33)]
    y = 1.5 * x[:, 0] - 0.4
    weights = np.zeros(2)
    shards = [np.arange(7), np.arange(7, 33)]
    max_error = 0.0
    with ProcessPoolExecutor(
        max_workers=2, mp_context=mp.get_context("spawn")
    ) as pool:
        for version in range(20):
            tasks = [
                (i, x[ix], y[ix], weights.copy(), version)
                for i, ix in enumerate(shards)
            ]
            results = list(pool.map(shard_gradient, tasks, timeout=15))
            gradient, loss = reduce_gradients(
                results,
                expected_ids=[0, 1],
                weights=weights,
                version=version,
            )
            full = 2 * x.T @ (x @ weights - y) / len(x)
            max_error = max(
                max_error, float(np.max(np.abs(full - gradient)))
            )
            np.testing.assert_allclose(
                gradient, full, rtol=1e-12, atol=1e-12
            )
            if version == 0:
                initial = loss
                naive = np.mean(
                    [r["gradient_sum"] / r["count"] for r in results],
                    axis=0,
                )
                naive_error = float(np.max(np.abs(naive - full)))
                assert naive_error > 1e-4
                stale = [dict(results[0], version=-1), results[1]]
                try:
                    reduce_gradients(
                        stale,
                        expected_ids=[0, 1],
                        weights=weights,
                        version=version,
                    )
                except ValueError:
                    pass
                else:
                    raise AssertionError("Stale gradients accepted")
            weights -= 0.1 * gradient
    final = float(np.mean((x @ weights - y) ** 2))
    assert final < initial * 0.01
    return {
        "workers": 2,
        "shard_sizes": [7, 26],
        "max_gradient_error": max_error,
        "naive_unweighted_error": naive_error,
        "stale_replica_rejected": True,
        "initial_loss": initial,
        "final_loss": final,
        "scope": "Exact summed-gradient aggregation on two local CPU processes; no cluster throughput claim.",
    }


if __name__ == "__main__":
    print(json.dumps(demo(), indent=2))
