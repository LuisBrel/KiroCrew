"""Opt-in training-efficiency primitives adapted from Neural Rule Packing Lab v1.16/v1.17.

Exact-objective helpers only. They do not select models, authorize promotion, or
claim hardware speed. FP32/FP64 chunked CE bounds the materialized logit tile,
not total training memory.
"""
from __future__ import annotations
from dataclasses import dataclass, field
import math
from typing import Sequence
import torch
from torch import Tensor
from torch.nn import functional as F
from torch.autograd.function import once_differentiable

@dataclass(frozen=True)
class TokenBatch:
    x: Tensor
    y: Tensor
    lengths: tuple[int,...]
    answers: tuple[int,...]
    valid_indices: Tensor = field(init=False,repr=False,compare=False)
    answer_indices: Tensor = field(init=False,repr=False,compare=False)
    def __post_init__(self):
        object.__setattr__(self,"lengths",tuple(self.lengths)); object.__setattr__(self,"answers",tuple(self.answers))
        if self.x.ndim!=2 or self.x.shape!=self.y.shape or self.x.dtype!=torch.long or self.y.dtype!=torch.long:
            raise ValueError("matching int64 batch/time tensors required")
        if self.x.device!=self.y.device or len(self.lengths)!=len(self.x) or len(self.answers)!=len(self.x) or not self.lengths:
            raise ValueError("nonempty matching metadata required")
        if any(type(n) is not int or not 1<=n<=self.x.shape[1] for n in self.lengths):
            raise ValueError("invalid nonpadding length")
        if any(type(p) is not int or not 0<=p<n for p,n in zip(self.answers,self.lengths)):
            raise ValueError("answer must be a supervised position")
        valid=[i*self.x.shape[1]+j for i,n in enumerate(self.lengths) for j in range(n)]
        offset=0; answers=[]
        for n,p in zip(self.lengths,self.answers): answers.append(offset+p); offset+=n
        object.__setattr__(self,"valid_indices",torch.tensor(valid,dtype=torch.long,device=self.x.device))
        object.__setattr__(self,"answer_indices",torch.tensor(answers,dtype=torch.long,device=self.x.device))
    @property
    def live_tokens(self): return sum(self.lengths)
    def cropped(self,multiple:int=1):
        if type(multiple) is not int or multiple<1: raise ValueError("positive bucket multiple required")
        width=min(self.x.shape[1],math.ceil(max(self.lengths)/multiple)*multiple)
        return TokenBatch(self.x[:,:width].contiguous(),self.y[:,:width].contiguous(),self.lengths,self.answers)
    def split(self,size:int):
        if type(size) is not int or size<=0: raise ValueError("positive microbatch size required")
        return [TokenBatch(self.x[i:i+size],self.y[i:i+size],self.lengths[i:i+size],self.answers[i:i+size]) for i in range(0,len(self.x),size)]

def collate(sequences:Sequence[Sequence[int]],padded_size:int,answer_positions:Sequence[int]|None=None)->TokenBatch:
    if type(padded_size) is not int or padded_size<1 or not sequences: raise ValueError("nonempty sequences required")
    if any(not 2<=len(s)<=padded_size+1 or any(type(t) is not int or t<0 for t in s) for s in sequences):
        raise ValueError("invalid sequence; truncation is never implicit")
    lengths=tuple(len(s)-1 for s in sequences); answers=tuple(answer_positions) if answer_positions is not None else tuple(n-1 for n in lengths)
    x=torch.zeros(len(sequences),padded_size,dtype=torch.long); y=torch.zeros_like(x)
    for i,s in enumerate(sequences): x[i,:len(s)-1]=torch.tensor(s[:-1]); y[i,:len(s)-1]=torch.tensor(s[1:])
    return TokenBatch(x,y,lengths,answers)

def loss_contribution(logits:Tensor,batch:TokenBatch,*,total_live:int,total_examples:int,token_weight:float=.2,answer_weight:float=1.):
    if total_live<batch.live_tokens or total_examples<len(batch.x): raise ValueError("whole-update denominators required")
    if logits.ndim!=3 or logits.shape[:2]!=batch.y.shape or logits.device!=batch.y.device: raise ValueError("logits do not match batch")
    if any(not math.isfinite(v) or v<0 for v in (token_weight,answer_weight)) or token_weight+answer_weight==0: raise ValueError("invalid weights")
    active=logits.reshape(-1,logits.shape[-1]).index_select(0,batch.valid_indices)
    targets=batch.y.reshape(-1).index_select(0,batch.valid_indices)
    per=F.cross_entropy(active,targets,reduction="none")
    return token_weight*per.sum()/total_live + answer_weight*per.index_select(0,batch.answer_indices).sum()/total_examples

class _ChunkedCE(torch.autograd.Function):
    @staticmethod
    def forward(ctx,x,weight,targets,coefficients,chunk_rows):
        ctx.save_for_backward(x,weight,targets,coefficients); ctx.chunk_rows=chunk_rows; total=x.new_zeros(())
        with torch.autocast(device_type=x.device.type,enabled=False):
            for start in range(0,len(x),chunk_rows):
                stop=min(start+chunk_rows,len(x)); logits=F.linear(x[start:stop],weight)
                total.add_((F.cross_entropy(logits,targets[start:stop],reduction="none")*coefficients[start:stop]).sum())
        return total
    @staticmethod
    @once_differentiable
    def backward(ctx,grad_output):
        x,weight,targets,coefficients=ctx.saved_tensors
        dx=torch.empty_like(x) if ctx.needs_input_grad[0] else None
        dw=torch.zeros_like(weight) if ctx.needs_input_grad[1] else None
        with torch.autocast(device_type=x.device.type,enabled=False):
            for start in range(0,len(x),ctx.chunk_rows):
                stop=min(start+ctx.chunk_rows,len(x)); derivative=F.linear(x[start:stop],weight).softmax(-1)
                derivative[torch.arange(stop-start,device=x.device),targets[start:stop]]-=1
                derivative.mul_((coefficients[start:stop]*grad_output)[:,None])
                if dx is not None: dx[start:stop]=derivative@weight
                if dw is not None: dw.addmm_(derivative.T,x[start:stop])
        return dx,dw,None,None,None

def weighted_linear_ce(x:Tensor,weight:Tensor,targets:Tensor,coefficients:Tensor,*,chunk_rows:int|None=None):
    if x.ndim!=2 or weight.ndim!=2 or not len(x) or x.shape[1]!=weight.shape[1]: raise ValueError("compatible matrices required")
    if x.dtype not in (torch.float32,torch.float64) or weight.dtype!=x.dtype: raise ValueError("matching FP32/FP64 required")
    if targets.shape!=(len(x),) or targets.dtype!=torch.long or coefficients.shape!=(len(x),) or coefficients.dtype!=x.dtype: raise ValueError("invalid targets/coefficients")
    if any(t.device!=x.device for t in (weight,targets,coefficients)): raise ValueError("one device required")
    if coefficients.requires_grad or not bool(torch.isfinite(coefficients).all()) or bool((coefficients<0).any()): raise ValueError("fixed finite nonnegative coefficients required")
    if chunk_rows is not None and (type(chunk_rows) is not int or chunk_rows<=0): raise ValueError("positive chunk size required")
    active=coefficients>0
    if not bool(active.any()): raise ValueError("positive supervision required")
    if not bool(active.all()): x,targets,coefficients=x[active],targets[active],coefficients[active]
    if bool(((targets<0)|(targets>=len(weight))).any()): raise ValueError("active target outside vocabulary")
    if chunk_rows is None: return (F.cross_entropy(F.linear(x,weight),targets,reduction="none")*coefficients).sum()
    return _ChunkedCE.apply(x,weight,targets,coefficients,chunk_rows)
