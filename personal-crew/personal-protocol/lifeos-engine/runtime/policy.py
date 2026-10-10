"""Deterministic action and data-boundary policy helpers."""
from __future__ import annotations
from dataclasses import dataclass

LEVEL={f"A{i}":i for i in range(7)}
SENS={"public":0,"ordinary":1,"private":2,"sensitive":3,"restricted":4}

@dataclass(frozen=True)
class PolicyDecision:
    allowed: bool
    mode: str
    reason: str
    approval_required: bool=False

class PolicyEngine:
    def evaluate(self, *, action_level="A0", external=False, high_stakes=False, approved=False):
        if action_level not in LEVEL: return PolicyDecision(False,"deny","unknown action level")
        if high_stakes or action_level=="A6": return PolicyDecision(False,"deny","high-impact final action is never autonomous")
        if external and LEVEL[action_level]>=4 and not approved:
            return PolicyDecision(False,"approval","explicit user approval required",True)
        return PolicyDecision(True,"allow","within deterministic policy")
