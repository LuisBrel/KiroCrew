from __future__ import annotations

"""Executable reference for the main self-improving architecture.

The model is intentionally conventional enough to train and falsify on CPUs,
while exposing the mechanisms the project studies: an always-on recurrent
backbone, a weight-tied procedural refiner, routed residual specialists,
calibrated halting, and optional transition-state supervision.
"""

from dataclasses import dataclass
import math

import torch
from torch import Tensor, nn
import torch.nn.functional as F


class RMSNorm(nn.Module):
    def __init__(self, width: int, eps: float = 1e-6):
        super().__init__()
        self.weight = nn.Parameter(torch.ones(width))
        self.eps = eps

    def forward(self, x: Tensor) -> Tensor:
        scale = x.float().pow(2).mean(-1, keepdim=True).add(self.eps).rsqrt()
        return x * scale.to(x.dtype) * self.weight


@dataclass(frozen=True)
class MainConfig:
    vocab_size: int
    width: int = 64
    backbone_layers: int = 1
    specialists: int = 3
    expert_multiplier: int = 4
    refinement_steps: int = 2
    max_refinement_steps: int = 6
    max_positions: int = 256
    dropout: float = 0.0
    transition_classes: int = 0

    def __post_init__(self) -> None:
        if self.width <= 0 or self.backbone_layers <= 0:
            raise ValueError("width and backbone_layers must be positive")
        if self.specialists <= 0 or self.expert_multiplier < 2:
            raise ValueError("invalid specialist configuration")
        if not 1 <= self.refinement_steps <= self.max_refinement_steps:
            raise ValueError("invalid refinement depth")


@dataclass
class MainOutput:
    logits: Tensor
    router_logits: Tensor
    router_probabilities: Tensor
    refinement_trace: tuple[Tensor, ...]
    halting: Tensor
    hidden_states: Tensor
    transition_logits: Tensor | None = None


class RecurrentBackboneBlock(nn.Module):
    """Residual GRU + SwiGLU block with an explicit padding contract."""

    def __init__(self, width: int, multiplier: int, dropout: float,
                 residual_scale: float):
        super().__init__()
        self.norm1 = RMSNorm(width)
        self.recurrent = nn.GRU(width, width, batch_first=True)
        self.norm2 = RMSNorm(width)
        inner = width * multiplier
        self.up = nn.Linear(width, inner * 2, bias=False)
        self.down = nn.Linear(inner, width, bias=False)
        self.dropout = nn.Dropout(dropout)
        self.residual_scale = residual_scale

    def forward(self, x: Tensor, attention_mask: Tensor | None = None) -> Tensor:
        recurrent, _ = self.recurrent(self.norm1(x))
        x = x + self.residual_scale * self.dropout(recurrent)
        gate, value = self.up(self.norm2(x)).chunk(2, dim=-1)
        x = x + self.residual_scale * self.dropout(
            self.down(F.silu(gate) * value)
        )
        if attention_mask is not None:
            x = x * attention_mask[..., None].to(x.dtype)
        return x


class TiedRefiner(nn.Module):
    def __init__(self, width: int, max_steps: int):
        super().__init__()
        self.max_steps = max_steps
        self.norm = RMSNorm(width)
        self.cell = nn.GRUCell(width, width)
        self.depth = nn.Embedding(max_steps, width)
        self.gate = nn.Linear(width * 2, width)
        self.halt = nn.Linear(width, 1)

    def forward(self, hidden: Tensor, steps: int,
                attention_mask: Tensor | None = None
                ) -> tuple[Tensor, tuple[Tensor, ...], Tensor]:
        if not 1 <= steps <= self.max_steps:
            raise ValueError("invalid refinement depth")
        batch, time, width = hidden.shape
        state = hidden.reshape(batch * time, width)
        flat_mask = None if attention_mask is None else attention_mask.reshape(-1, 1)
        trace: list[Tensor] = []
        halting: list[Tensor] = []
        scale = 1.0 / math.sqrt(steps)
        for depth in range(steps):
            conditioned = self.norm(state) + self.depth.weight[depth]
            proposal = self.cell(conditioned, state)
            gate = torch.sigmoid(self.gate(torch.cat((state, proposal), dim=-1)))
            state = state + scale * gate * (proposal - state)
            if flat_mask is not None:
                state = state * flat_mask.to(state.dtype)
            step_state = state.view(batch, time, width)
            trace.append(step_state)
            halting.append(torch.sigmoid(self.halt(step_state)).squeeze(-1))
        return state.view(batch, time, width), tuple(trace), torch.stack(halting, dim=1)


class Specialist(nn.Module):
    def __init__(self, width: int, multiplier: int):
        super().__init__()
        self.norm = RMSNorm(width)
        inner = width * multiplier
        self.up = nn.Linear(width, inner * 2, bias=False)
        self.down = nn.Linear(inner, width, bias=False)

    def forward(self, x: Tensor) -> Tensor:
        gate, value = self.up(self.norm(x)).chunk(2, dim=-1)
        return self.down(F.silu(gate) * value)


class SelfImprovingLM(nn.Module):
    """Always-on recurrent core, tied procedures, and routed residual experts."""

    def __init__(self, config: MainConfig):
        super().__init__()
        self.config = config
        self.token_embedding = nn.Embedding(config.vocab_size, config.width)
        self.position_embedding = nn.Embedding(config.max_positions, config.width)
        scale = 1.0 / math.sqrt(config.backbone_layers)
        self.backbone = nn.ModuleList([
            RecurrentBackboneBlock(
                config.width, config.expert_multiplier, config.dropout, scale
            )
            for _ in range(config.backbone_layers)
        ])
        self.refiner = TiedRefiner(config.width, config.max_refinement_steps)
        self.router = nn.Linear(config.width, config.specialists)
        self.specialists = nn.ModuleList([
            Specialist(config.width, config.expert_multiplier)
            for _ in range(config.specialists)
        ])
        self.norm = RMSNorm(config.width)
        self.lm_head = nn.Linear(config.width, config.vocab_size, bias=False)
        self.lm_head.weight = self.token_embedding.weight
        self.transition_head = (
            nn.Linear(config.width, config.transition_classes)
            if config.transition_classes > 0 else None
        )

    def forward(self, input_ids: Tensor, *, attention_mask: Tensor | None = None,
                task_ids: Tensor | None = None, oracle_routing: bool = False,
                refinement_steps: int | None = None) -> MainOutput:
        batch, time = input_ids.shape
        if time > self.config.max_positions:
            raise ValueError("sequence exceeds max_positions")
        positions = torch.arange(time, device=input_ids.device)
        hidden = self.token_embedding(input_ids) + self.position_embedding(positions)[None]
        if attention_mask is not None:
            hidden = hidden * attention_mask[..., None].to(hidden.dtype)
        for block in self.backbone:
            hidden = block(hidden, attention_mask)
        hidden, trace, halting = self.refiner(
            hidden, refinement_steps or self.config.refinement_steps,
            attention_mask,
        )
        if attention_mask is None:
            pooled = hidden[:, -1]
        else:
            index = attention_mask.long().sum(1).clamp_min(1) - 1
            pooled = hidden[torch.arange(batch, device=hidden.device), index]
        router_logits = self.router(pooled)
        if oracle_routing:
            if task_ids is None:
                raise ValueError("task_ids required for oracle routing")
            probabilities = F.one_hot(task_ids, self.config.specialists).to(hidden.dtype)
        else:
            probabilities = router_logits.softmax(-1)
        expert_outputs = torch.stack(
            [expert(hidden) for expert in self.specialists], dim=1
        )
        mixture = torch.einsum("be,betd->btd", probabilities, expert_outputs)
        consolidated = self.norm(hidden + mixture)
        transition_logits = (
            self.transition_head(consolidated)
            if self.transition_head is not None else None
        )
        return MainOutput(
            self.lm_head(consolidated), router_logits, probabilities, trace,
            halting, consolidated, transition_logits,
        )

    def objective(self, output: MainOutput, labels: Tensor,
                  *, task_ids: Tensor | None = None,
                  transition_targets: Tensor | None = None,
                  transition_weight: float = 0.25
                  ) -> tuple[Tensor, dict[str, float]]:
        language = F.cross_entropy(
            output.logits.flatten(0, 1), labels.flatten(), ignore_index=-100
        )
        router = language.new_zeros(()) if task_ids is None else F.cross_entropy(
            output.router_logits, task_ids
        )
        compute = (1.0 - output.halting).mean()
        stability = language.new_zeros(())
        if len(output.refinement_trace) > 1:
            stability = torch.stack([
                (right - left.detach()).pow(2).mean()
                for left, right in zip(
                    output.refinement_trace, output.refinement_trace[1:]
                )
            ]).mean()
        transition = language.new_zeros(())
        if transition_targets is not None:
            if output.transition_logits is None:
                raise ValueError("transition targets require transition_classes")
            transition = F.cross_entropy(
                output.transition_logits.flatten(0, 1),
                transition_targets.flatten(), ignore_index=-100,
            )
        loss = (
            language + 0.1 * router + 0.01 * compute
            + 0.02 * stability + transition_weight * transition
        )
        return loss, {
            "loss": float(loss.detach()),
            "language": float(language.detach()),
            "router": float(router.detach()),
            "compute": float(compute.detach()),
            "stability": float(stability.detach()),
            "transition": float(transition.detach()),
        }

    def architecture_summary(self) -> dict[str, int | float]:
        return {
            "width": self.config.width,
            "backbone_layers": self.config.backbone_layers,
            "specialists": self.config.specialists,
            "refinement_steps": self.config.refinement_steps,
            "parameters": sum(p.numel() for p in self.parameters()),
        }
