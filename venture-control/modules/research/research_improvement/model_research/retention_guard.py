"""Validation-only retention guard adapted from Neural Rule Packing Lab v1.13.

Same-layout interpolation only. Validation admission is not an unseen-data guarantee.
"""
from __future__ import annotations
import copy, math
from dataclasses import dataclass
from collections.abc import Mapping,Sequence
import torch
from torch import nn

@dataclass(frozen=True)
class DomainCount:
    correct:int
    examples:int
    def __post_init__(self):
        if type(self.correct) is not int or type(self.examples) is not int or not 0<=self.correct<=self.examples or self.examples<=0:
            raise ValueError("valid integer counts required")
    @property
    def accuracy(self): return self.correct/self.examples

@dataclass(frozen=True)
class ValidationBlend:
    alpha:float
    domains:Mapping[str,DomainCount]
    def __post_init__(self):
        if not math.isfinite(self.alpha) or not 0<=self.alpha<=1: raise ValueError("alpha outside [0,1]")
        if not self.domains or not all(isinstance(k,str) and k and isinstance(v,DomainCount) for k,v in self.domains.items()):
            raise ValueError("named validation domains required")

def choose_validation_blend(rows:Sequence[ValidationBlend],*,required_domains:Sequence[str],tolerance:float=.015):
    if not math.isfinite(tolerance) or not 0<=tolerance<1: raise ValueError("invalid tolerance")
    names=list(required_domains)
    if not names or len(set(names))!=len(names): raise ValueError("unique required domains necessary")
    if not rows or any(not isinstance(r,ValidationBlend) for r in rows): raise TypeError("typed validation records required")
    if len({r.alpha for r in rows})!=len(rows) or sum(r.alpha==0 for r in rows)!=1: raise ValueError("unique alphas including base required")
    if any(set(r.domains)!=set(names) for r in rows): raise ValueError("domain mismatch")
    base=next(r for r in rows if r.alpha==0)
    if any(r.domains[k].examples!=base.domains[k].examples for r in rows for k in names): raise ValueError("sample counts differ")
    eligible=[r for r in rows if all(r.domains[k].accuracy>=base.domains[k].accuracy-tolerance for k in names)]
    selected=min(eligible,key=lambda r:(-sum(r.domains[k].accuracy for k in names)/len(names),r.alpha))
    return selected.alpha,{"eligible_alphas":[r.alpha for r in eligible],"selected_alpha":selected.alpha,"tolerance":tolerance,"required_domains":names,"unseen_retention_guaranteed":False}

def interpolate(base:nn.Module,candidate:nn.Module,alpha:float)->nn.Module:
    if not math.isfinite(alpha) or not 0<=alpha<=1: raise ValueError("invalid alpha")
    if type(base) is not type(candidate): raise ValueError("same model class required")
    a,b=base.state_dict(),candidate.state_dict()
    if a.keys()!=b.keys(): raise ValueError("state key mismatch")
    result={}
    for key,value in a.items():
        other=b[key]
        if value.shape!=other.shape or value.dtype!=other.dtype or value.device!=other.device: raise ValueError("state mismatch")
        if value.is_floating_point():
            if not bool(torch.isfinite(value).all() and torch.isfinite(other).all()): raise ValueError("nonfinite state")
            result[key]=value.clone() if alpha==0 else (other.clone() if alpha==1 else torch.lerp(value,other,alpha))
        else:
            if not torch.equal(value,other): raise ValueError("nonfloating state differs")
            result[key]=value.clone()
    model=copy.deepcopy(base); model.load_state_dict(result,strict=True)
    return model.requires_grad_(False).eval()
