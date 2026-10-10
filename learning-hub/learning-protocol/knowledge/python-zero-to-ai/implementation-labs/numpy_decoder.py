"""A complete small decoder language model, authored for Learning Protocol.

One causal attention head, learned token/position embeddings, pre-normalization,
ReLU feed-forward residual, final normalization, cross-entropy, manual gradients,
SGD, checkpoint round-trip and generation. No autograd, downloaded weights or API.
Not the original encoder-decoder Transformer and not a general-purpose chatbot.
Run: python numpy_decoder.py --steps 300
"""

from __future__ import annotations
import argparse
import json
import math
import numpy as np


def softmax(x):
    e = np.exp(x - x.max(axis=-1, keepdims=True))
    return e / e.sum(axis=-1, keepdims=True)


def norm(x):
    centered = x - x.mean(axis=-1, keepdims=True)
    inverse = 1 / np.sqrt((centered**2).mean(axis=-1, keepdims=True) + 1e-5)
    return centered * inverse, inverse


def norm_backward(gradient, normalized, inverse):
    return inverse * (
        gradient
        - gradient.mean(axis=-1, keepdims=True)
        - normalized * (gradient * normalized).mean(axis=-1, keepdims=True)
    )


class Decoder:
    def __init__(
        self,
        vocabulary: int,
        context: int = 12,
        width: int = 12,
        seed: int = 7,
    ):
        if not (
            2 <= vocabulary <= 512
            and 2 <= context <= 64
            and 2 <= width <= 64
        ):
            raise ValueError(
                "Teaching model dimensions outside supported bounds"
            )
        self.config = dict(
            vocabulary=vocabulary, context=context, width=width, seed=seed
        )
        self.rng = np.random.default_rng(seed)

        def weight(shape):
            return self.rng.normal(0, 0.15, shape)

        self.p = {
            "token": weight((vocabulary, width)),
            "position": weight((context, width)),
            "q": weight((width, width)),
            "k": weight((width, width)),
            "v": weight((width, width)),
            "o": weight((width, width)),
            "f1": weight((width, 2 * width)),
            "b1": np.zeros(2 * width),
            "f2": weight((2 * width, width)),
            "b2": np.zeros(width),
            "out": weight((width, vocabulary)),
            "bias": np.zeros(vocabulary),
        }

    def _check(self, ids):
        ids = np.asarray(ids)
        if (
            ids.ndim != 2
            or ids.size == 0
            or ids.shape[1] > self.config["context"]
        ):
            raise ValueError(
                "Token IDs must have nonempty (batch, time) shape within context"
            )
        if (
            ids.dtype.kind not in "iu"
            or ids.min() < 0
            or ids.max() >= self.config["vocabulary"]
        ):
            raise ValueError("Token IDs must be in-range integers")
        return ids

    def forward(self, ids):
        ids = self._check(ids)
        p = self.p
        time = ids.shape[1]
        x = p["token"][ids] + p["position"][:time]
        z1, inv1 = norm(x)
        q, k, v = z1 @ p["q"], z1 @ p["k"], z1 @ p["v"]
        scores = q @ k.swapaxes(-1, -2) / math.sqrt(self.config["width"])
        forbidden = np.triu(np.ones((time, time), dtype=bool), 1)
        attention = softmax(np.where(forbidden, -1e30, scores))
        mixed = attention @ v
        x2 = x + mixed @ p["o"]
        z2, inv2 = norm(x2)
        pre = z2 @ p["f1"] + p["b1"]
        hidden = np.maximum(pre, 0)
        y = x2 + hidden @ p["f2"] + p["b2"]
        z3, inv3 = norm(y)
        logits = z3 @ p["out"] + p["bias"]
        cache = (
            ids,
            z1,
            inv1,
            q,
            k,
            v,
            attention,
            mixed,
            z2,
            inv2,
            pre,
            hidden,
            z3,
            inv3,
        )
        return logits, cache

    def loss_and_grad(self, ids, targets):
        targets = self._check(targets)
        logits, cache = self.forward(ids)
        if targets.shape != logits.shape[:2]:
            raise ValueError("Target shape differs from inputs")
        flat = logits.reshape(-1, logits.shape[-1])
        target = targets.ravel()
        shifted = flat - flat.max(axis=1, keepdims=True)
        logp = shifted - np.log(np.exp(shifted).sum(axis=1, keepdims=True))
        loss = float(-logp[np.arange(len(target)), target].mean())
        dlog = np.exp(logp)
        dlog[np.arange(len(target)), target] -= 1
        dlog = (dlog / len(target)).reshape(logits.shape)
        (
            ids,
            z1,
            inv1,
            q,
            k,
            v,
            attention,
            mixed,
            z2,
            inv2,
            pre,
            hidden,
            z3,
            inv3,
        ) = cache
        p = self.p
        g = {name: np.zeros_like(value) for name, value in p.items()}

        def matrix_grad(left, right):
            return left.reshape(-1, left.shape[-1]).T @ right.reshape(
                -1, right.shape[-1]
            )

        g["out"] = matrix_grad(z3, dlog)
        g["bias"] = dlog.sum(axis=(0, 1))
        dy = norm_backward(dlog @ p["out"].T, z3, inv3)
        g["f2"] = matrix_grad(hidden, dy)
        g["b2"] = dy.sum(axis=(0, 1))
        dpre = (dy @ p["f2"].T) * (pre > 0)
        g["f1"] = matrix_grad(z2, dpre)
        g["b1"] = dpre.sum(axis=(0, 1))
        dx2 = dy + norm_backward(dpre @ p["f1"].T, z2, inv2)
        g["o"] = matrix_grad(mixed, dx2)
        dmixed = dx2 @ p["o"].T
        da = dmixed @ v.swapaxes(-1, -2)
        dv = attention.swapaxes(-1, -2) @ dmixed
        ds = attention * (da - (da * attention).sum(axis=-1, keepdims=True))
        dq = ds @ k / math.sqrt(self.config["width"])
        dk = ds.swapaxes(-1, -2) @ q / math.sqrt(self.config["width"])
        g["q"] = matrix_grad(z1, dq)
        g["k"] = matrix_grad(z1, dk)
        g["v"] = matrix_grad(z1, dv)
        dz1 = dq @ p["q"].T + dk @ p["k"].T + dv @ p["v"].T
        dx = dx2 + norm_backward(dz1, z1, inv1)
        # Repeated tokens need accumulated gradients, not advanced-index assignment.
        np.add.at(g["token"], ids.ravel(), dx.reshape(-1, dx.shape[-1]))
        g["position"][: ids.shape[1]] = dx.sum(axis=0)
        return loss, g

    def step(self, gradients, rate=0.05):
        if not math.isfinite(rate) or rate <= 0:
            raise ValueError("Invalid learning rate")
        if set(gradients) != set(self.p):
            raise ValueError("Gradient keys differ from parameters")
        if any(
            g.shape != self.p[n].shape or not np.isfinite(g).all()
            for n, g in gradients.items()
        ):
            raise ValueError("Invalid gradient shape or nonfinite values")
        magnitude = math.sqrt(
            sum(float((g * g).sum()) for g in gradients.values())
        )
        scale = min(1.0, 1.0 / max(magnitude, 1e-12))
        for name in self.p:
            self.p[name] -= rate * scale * gradients[name]

    def dumps(self):
        return json.dumps(
            {
                "version": 1,
                "config": self.config,
                "rng": self.rng.bit_generator.state,
                "parameters": {k: v.tolist() for k, v in self.p.items()},
            },
            sort_keys=True,
            allow_nan=False,
        )

    @classmethod
    def loads(cls, text):
        if len(text) > 4_000_000:
            raise ValueError("Checkpoint exceeds teaching-model limit")
        data = json.loads(text)
        if data.get("version") != 1:
            raise ValueError("Unsupported checkpoint version")
        model = cls(**data["config"])
        if set(data["parameters"]) != set(model.p):
            raise ValueError("Checkpoint parameter names differ")
        for key, expected in model.p.items():
            value = np.asarray(data["parameters"][key], dtype=float)
            if (
                value.shape != expected.shape
                or not np.isfinite(value).all()
            ):
                raise ValueError("Invalid checkpoint array: " + key)
            model.p[key] = value
        model.rng.bit_generator.state = data["rng"]
        return model

    def generate(self, prefix, count=20, temperature=0.8):
        if not prefix or not 0 <= count <= 200 or not 0 < temperature <= 5:
            raise ValueError("Invalid generation bounds")
        result = list(prefix)
        self._check(np.asarray([result[-self.config["context"] :]]))
        for _ in range(count):
            logits, _ = self.forward(
                np.asarray([result[-self.config["context"] :]])
            )
            probability = softmax(logits[0, -1] / temperature)
            result.append(
                int(self.rng.choice(len(probability), p=probability))
            )
        return result


def gradient_check(model, ids, targets, epsilon=1e-5, probes=2):
    _, analytic = model.loss_and_grad(ids, targets)
    maximum = 0.0
    for name, parameter in model.p.items():
        indices = np.linspace(0, parameter.size - 1, probes, dtype=int)
        for flat_index in indices:
            index = np.unravel_index(flat_index, parameter.shape)
            old = float(parameter[index])
            try:
                parameter[index] = old + epsilon
                plus, _ = model.loss_and_grad(ids, targets)
                parameter[index] = old - epsilon
                minus, _ = model.loss_and_grad(ids, targets)
            finally:
                parameter[index] = old
            numerical = (plus - minus) / (2 * epsilon)
            error = abs(numerical - analytic[name][index])
            maximum = max(maximum, float(error))
    return maximum


def demo(steps=300):
    if not 1 <= steps <= 5000:
        raise ValueError("Use 1–5000 steps for this bounded lab")
    sentences = [
        f"{color} {animal} sees {other}.\n"
        for color in ["red", "blue", "green"]
        for animal in ["fox", "bird"]
        for other in ["stars", "rain", "snow"]
    ]
    # Split whole authored sentences before making overlapping windows.
    train = [s for i, s in enumerate(sentences) if i % 5 != 0]
    held = [s for i, s in enumerate(sentences) if i % 5 == 0]
    alphabet = "\n .abcdefghijklmnopqrstuvwxyz"  # fixed a priori, not fitted on held-out text
    lookup = {char: i for i, char in enumerate(alphabet)}
    context = 10

    def windows(texts):
        rows = [
            np.array([lookup[c] for c in s[start : start + context + 1]])
            for s in texts
            for start in range(len(s) - context)
        ]
        data = np.stack(rows)
        return data[:, :-1], data[:, 1:]

    x, y = windows(train)
    vx, vy = windows(held)
    model = Decoder(len(alphabet), context=context)
    numerical_error = gradient_check(model, x[:2], y[:2])
    initial, _ = model.loss_and_grad(x, y)
    for _ in range(steps):
        batch = model.rng.integers(len(x), size=8)
        _, gradient = model.loss_and_grad(x[batch], y[batch])
        model.step(gradient)
    final, _ = model.loss_and_grad(x, y)
    validation, _ = model.loss_and_grad(vx, vy)
    restored = Decoder.loads(model.dumps())
    np.testing.assert_array_equal(
        model.forward(vx)[0], restored.forward(vx)[0]
    )
    # A future token cannot affect a past-position prediction.
    changed = x[:1].copy()
    changed[0, -1] = (changed[0, -1] + 1) % len(alphabet)
    np.testing.assert_allclose(
        model.forward(x[:1])[0][:, :-1],
        model.forward(changed)[0][:, :-1],
        atol=1e-12,
    )
    generated = model.generate([lookup[c] for c in "red "])
    return {
        "scope": "Authored miniature language task, not general language competence",
        "parameters": sum(p.size for p in model.p.values()),
        "steps": steps,
        "initial_loss": initial,
        "training_loss": final,
        "held_out_loss": validation,
        "gradient_max_abs_error": numerical_error,
        "round_trip": True,
        "causal_test": True,
        "sample": "".join(alphabet[i] for i in generated),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--steps", type=int, default=300)
    args = parser.parse_args()
    print(json.dumps(demo(args.steps), indent=2))
