"""Deterministic action, grant, and sensitivity policy."""
from __future__ import annotations
from dataclasses import dataclass
from datetime import datetime,timezone
from typing import Any
LEVELS={f'A{i}':i for i in range(7)}
SENSITIVITY={'public':0,'ordinary':1,'private':2,'sensitive':3,'restricted':4}

@dataclass(frozen=True)
class PolicyDecision:
    allowed:bool; mode:str; reason:str; approval_required:bool=False
    def as_dict(self): return {'allowed':self.allowed,'mode':self.mode,'reason':self.reason,'approval_required':self.approval_required}

class PolicyEngine:
    def evaluate(self,*,action_level='A0',sensitivity='ordinary',external_effect=False,high_stakes=False,grant:dict[str,Any]|None=None,operation='read',resource='*',principal='agent')->PolicyDecision:
        if action_level not in LEVELS or sensitivity not in SENSITIVITY: return PolicyDecision(False,'deny','unknown policy classification')
        if high_stakes or action_level=='A6': return PolicyDecision(False,'deny','high-impact final action is never autonomous')
        if grant is None:
            if not external_effect and operation in {'read','query','reflect'} and LEVELS[action_level]<=1: return PolicyDecision(True,'allow','safe local read or analysis')
            return PolicyDecision(False,'deny','no applicable grant')
        if grant.get('status','active')!='active': return PolicyDecision(False,'deny','grant inactive')
        if grant.get('expires_at'):
            try: expiry=datetime.fromisoformat(str(grant['expires_at']).replace('Z','+00:00'))
            except ValueError: return PolicyDecision(False,'deny','invalid grant expiry')
            if expiry<=datetime.now(timezone.utc): return PolicyDecision(False,'deny','grant expired')
        if resource not in set(grant.get('resources',['*'])) and '*' not in set(grant.get('resources',[])): return PolicyDecision(False,'deny','resource outside grant')
        if operation not in set(grant.get('operations',['*'])) and '*' not in set(grant.get('operations',[])): return PolicyDecision(False,'deny','operation outside grant')
        if LEVELS[action_level]>LEVELS.get(grant.get('action_ceiling','A0'),0): return PolicyDecision(False,'deny','action exceeds grant ceiling')
        if SENSITIVITY[sensitivity]>SENSITIVITY.get(grant.get('sensitivity_ceiling','ordinary'),1): return PolicyDecision(False,'deny','sensitivity exceeds grant ceiling')
        if external_effect and LEVELS[action_level]>=4:
            if principal!='user': return PolicyDecision(True,'approval','external consequential action requires explicit user approval',True)
        return PolicyDecision(True,'allow','within grant')
