"""A complete small GPT-style pretraining/adaptation and recovery laboratory.
Requires Python 3.12 and torch 2.14.0 (separate optional lab environment).
Run: python torch_training.py
CPU, one thread, tiny original corpus; no model download or external API.
"""

from __future__ import annotations
from dataclasses import dataclass, asdict
import copy
import hashlib
import io
import json
import math
import torch
from torch import nn
from torch.nn import functional as F


@dataclass(frozen=True)
class Config:
    width: int = 32
    heads: int = 4
    layers: int = 2
    context: int = 24
    vocabulary: int = 257  # all UTF-8 bytes plus a boundary/padding token

    def validate(self):
        if (
            type(self.heads) is not int
            or not 1 <= self.heads <= 16
            or type(self.width) is not int
            or self.width % self.heads
        ):
            raise ValueError("Heads must divide width")
        if any(type(v) is not int for v in (self.layers, self.context, self.vocabulary)):
            raise ValueError("Layer, context and vocabulary sizes must be integers")
        if (
            not 8 <= self.width <= 512
            or not 1 <= self.layers <= 12
            or not 4 <= self.context <= 256
        ):
            raise ValueError(
                "Configuration outside declared laboratory limits"
            )
        if self.vocabulary != 257:
            raise ValueError("This tokenizer fixes vocabulary at 257")


class Block(nn.Module):
    def __init__(self, c):
        super().__init__()
        self.c = c
        self.norm1 = nn.LayerNorm(c.width)
        self.norm2 = nn.LayerNorm(c.width)
        self.qkv = nn.Linear(c.width, 3 * c.width)
        self.proj = nn.Linear(c.width, c.width)
        self.ff = nn.Sequential(
            nn.Linear(c.width, 4 * c.width),
            nn.GELU(),
            nn.Linear(4 * c.width, c.width),
        )

    def forward(self, x):
        batch, time, width = x.shape
        q, k, v = self.qkv(self.norm1(x)).chunk(3, dim=-1)

        def heads(a):
            return a.view(
                batch, time, self.c.heads, width // self.c.heads
            ).transpose(1, 2)

        attention = F.scaled_dot_product_attention(
            heads(q), heads(k), heads(v), is_causal=True, dropout_p=0.0
        )
        x = x + self.proj(
            attention.transpose(1, 2).contiguous().view(batch, time, width)
        )
        return x + self.ff(self.norm2(x))


class LanguageModel(nn.Module):
    def __init__(self, c=Config()):
        super().__init__()
        c.validate()
        self.config = c
        self.token = nn.Embedding(c.vocabulary, c.width)
        self.position = nn.Embedding(c.context, c.width)
        self.blocks = nn.Sequential(*(Block(c) for _ in range(c.layers)))
        self.norm = nn.LayerNorm(c.width)
        self.output = nn.Linear(c.width, c.vocabulary, bias=False)

    def forward(self, ids):
        if ids.ndim != 2 or not 1 <= ids.shape[1] <= self.config.context:
            raise ValueError("Input needs batch/time axes within context")
        x = self.token(ids) + self.position(
            torch.arange(ids.shape[1], device=ids.device)
        )
        return self.output(self.norm(self.blocks(x)))


def corpus(documents, context):
    if type(context) is not int or not 4 <= context <= 256:
        raise ValueError("Context must be an integer from 4 to 256")
    if (not isinstance(documents, (list, tuple)) or not documents
            or not all(isinstance(t, str) and t for t in documents)):
        raise ValueError("Supply nonempty authored text documents")
    rows = []
    targets = []
    for text in documents:
        # Split documents BEFORE constructing windows. No window crosses a document.
        tokens = [256] + list(text.encode("utf-8")) + [256]
        for start in range(0, len(tokens) - 1, context):
            segment = tokens[start : start + context + 1]
            if len(segment) < 2:
                continue
            n = len(segment) - 1
            rows.append(segment[:-1] + [256] * (context - n))
            targets.append(segment[1:] + [-100] * (context - n))
    return torch.tensor(rows), torch.tensor(targets)


def token_loss(model, x, y, reduction="mean"):
    return F.cross_entropy(
        model(x).flatten(0, 1),
        y.flatten(),
        ignore_index=-100,
        reduction=reduction,
    )


def train_step(model, optimizer, x, y, *, microbatch=2):
    if type(microbatch) is not int or microbatch < 1:
        raise ValueError("Invalid microbatch")
    model.train()
    optimizer.zero_grad(set_to_none=True)
    tokens = int((y != -100).sum())
    if tokens == 0:
        raise ValueError("No prediction targets")
    loss_value = 0.0
    for start in range(0, len(x), microbatch):
        loss = (
            token_loss(
                model,
                x[start : start + microbatch],
                y[start : start + microbatch],
                "sum",
            )
            / tokens
        )
        loss.backward()
        loss_value += float(loss.detach())
    torch.nn.utils.clip_grad_norm_(
        model.parameters(), 1.0, error_if_nonfinite=True
    )
    optimizer.step()
    return loss_value


def checkpoint(model, optimizer, step, generator, corpus_hash):
    buffer = io.BytesIO()
    torch.save(
        {
            "config": asdict(model.config),
            "model": model.state_dict(),
            "optimizer": optimizer.state_dict(),
            "step": step,
            "sampler": generator.get_state(),
            "torch_rng": torch.get_rng_state(),
            "corpus_sha256": corpus_hash,
        },
        buffer,
    )
    return buffer.getvalue()


def restore(raw, expected_corpus):
    if len(raw) > 64 * 1024 * 1024:
        raise ValueError("Checkpoint exceeds lab budget")
    # weights_only narrows deserialization; it does not authenticate an artifact.
    # Restore only an owned checkpoint from this bounded laboratory.
    data = torch.load(
        io.BytesIO(raw), map_location="cpu", weights_only=True
    )
    if data["corpus_sha256"] != expected_corpus:
        raise ValueError("Dataset identity mismatch")
    model = LanguageModel(Config(**data["config"]))
    model.load_state_dict(data["model"])
    optimizer = torch.optim.AdamW(model.parameters(), lr=0.003)
    optimizer.load_state_dict(data["optimizer"])
    generator = torch.Generator()
    generator.set_state(data["sampler"])
    torch.set_rng_state(data["torch_rng"])
    return model, optimizer, data["step"], generator


def memory_plan(model):
    count = sum(p.numel() for p in model.parameters())
    # FP32 params + gradients + two Adam moment arrays; NOT total peak memory.
    return {
        "parameters": count,
        "fp32_parameter_gradient_adam_bytes": 16 * count,
        "excludes": "Activations, attention workspaces, allocator overhead, extra copies and communication buffers.",
    }


def demo():
    torch.set_num_threads(1)
    torch.manual_seed(31)
    documents = [
        f"The {animal} sees {weather}. The {animal} rests."
        for animal in ("fox", "bird", "cat", "dog")
        for weather in ("rain", "snow", "sun")
    ]
    train_docs = documents[:9]
    held_docs = documents[9:]
    identity = hashlib.sha256(json.dumps(train_docs).encode()).hexdigest()
    x, y = corpus(train_docs, 24)
    vx, vy = corpus(held_docs, 24)
    model = LanguageModel()
    optimizer = torch.optim.AdamW(model.parameters(), lr=0.003)
    generator = torch.Generator().manual_seed(19)
    with torch.no_grad():
        initial = float(token_loss(model, x, y))
    # Unequal microbatches must match the gradient of the full token-mean loss.
    full = copy.deepcopy(model)
    split = copy.deepcopy(model)
    token_loss(full, x[:5], y[:5]).backward()
    n = int((y[:5] != -100).sum())
    for start in range(0, 5, 2):
        (
            token_loss(
                split,
                x[start : min(start + 2, 5)],
                y[start : min(start + 2, 5)],
                "sum",
            )
            / n
        ).backward()
    max_gradient_error = max(
        float((a.grad - b.grad).abs().max())
        for a, b in zip(full.parameters(), split.parameters())
    )
    assert max_gradient_error < 2e-6
    for step in range(40):
        ix = torch.randint(len(x), (7,), generator=generator)
        train_step(model, optimizer, x[ix], y[ix], microbatch=3)
    raw = checkpoint(model, optimizer, 40, generator, identity)
    resumed, opt2, next_step, generator2 = restore(raw, identity)
    assert next_step == 40
    ids = torch.randint(len(x), (7,), generator=generator)
    ids2 = torch.randint(len(x), (7,), generator=generator2)
    assert torch.equal(ids, ids2)
    train_step(model, optimizer, x[ids], y[ids], microbatch=3)
    train_step(resumed, opt2, x[ids2], y[ids2], microbatch=3)
    assert all(
        torch.equal(a, b)
        for a, b in zip(model.parameters(), resumed.parameters())
    )
    model.eval()
    with torch.no_grad():
        final = float(token_loss(model, x, y))
        held = float(token_loss(model, vx, vy))
        changed = x[:1].clone()
        changed[0, -1] = (changed[0, -1] + 1) % 257
        assert torch.allclose(
            model(x[:1])[:, :-1], model(changed)[:, :-1], atol=1e-6
        )
    assert final < initial
    # Adapt a COPY, retaining the pretraining artifact and resetting optimizer policy.
    adapted = copy.deepcopy(model)
    ax, ay = corpus(
        ["A task has a title. A completed task stays completed."], 24
    )
    adaptation_optimizer = torch.optim.AdamW(adapted.parameters(), lr=0.001)
    with torch.no_grad():
        adapt_before = float(token_loss(adapted, ax, ay))
    for _ in range(8):
        train_step(adapted, adaptation_optimizer, ax, ay)
    with torch.no_grad():
        adapt_after = float(token_loss(adapted, ax, ay))
    assert adapt_after < adapt_before
    try:
        restore(raw, "wrong corpus")
    except ValueError:
        pass
    else:
        raise AssertionError("Mismatched checkpoint corpus accepted")
    return {
        "torch_version": torch.__version__,
        "device": "cpu",
        "model": asdict(model.config),
        "memory_plan": memory_plan(model),
        "initial_loss": initial,
        "training_loss": final,
        "held_out_loss": held,
        "accumulation_max_gradient_error": max_gradient_error,
        "exact_resumed_next_update": True,
        "causal_boundary": True,
        "adaptation_before": adapt_before,
        "adaptation_after": adapt_after,
        "corpus_mismatch_rejected": True,
        "limits": "Small synthetic corpus and CPU test. Configurability is not a large-model benchmark; adaptation loss is not instruction-following quality.",
    }


if __name__ == "__main__":
    print(json.dumps(demo(), indent=2))
