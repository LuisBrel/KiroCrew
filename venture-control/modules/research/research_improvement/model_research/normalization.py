"""RMSNorm extracted from Neural Rule Packing Lab's main_model.py.

Origin: 85aaba9879afffae008251109da46a173e01722e, blob
6f3e577b9cafff8694660cd9c8053e2f645f813c. Only the normalization primitive
is needed by the hybrid reference; the old default model is not activated.
"""
import torch
from torch import Tensor, nn


class RMSNorm(nn.Module):
    def __init__(self, width: int, eps: float = 1e-6):
        super().__init__()
        self.weight = nn.Parameter(torch.ones(width))
        self.eps = eps

    def forward(self, x: Tensor) -> Tensor:
        scale = x.float().pow(2).mean(-1, keepdim=True).add(self.eps).rsqrt()
        return x * scale.to(x.dtype) * self.weight
